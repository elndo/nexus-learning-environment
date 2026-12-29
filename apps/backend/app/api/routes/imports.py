"""Safe, bounded, user-scoped PCAP/PCAPNG metadata and Nmap XML report import endpoints."""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from defusedxml import ElementTree as DefusedET
from defusedxml.common import DefusedXmlException
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, log_audit, verify_csrf
from app.db.models import ImportedArtifact, User
from app.db.session import get_db

router = APIRouter(prefix="/api/imports", tags=["imports"])

MAX_PCAP_BYTES = 5 * 1024 * 1024
MAX_NMAP_XML_BYTES = 2 * 1024 * 1024
MAX_PARSED_PACKETS = 50000


def parse_pcap_metadata(content: bytes) -> dict:
    """Parse PCAP or PCAPNG header & block/packet counts safely without external binaries."""
    if len(content) < 24:
        raise ValueError("File terlalu kecil untuk header PCAP/PCAPNG yang valid.")

    magic = content[:4]
    if magic in {b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"}:
        endian = "<"
        fmt_name = "PCAP (little-endian)"
    elif magic in {b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"}:
        endian = ">"
        fmt_name = "PCAP (big-endian)"
    elif magic == b"\x0a\x0d\x0d\x0a":
        # PCAPNG Section Header Block
        blocks = 0
        enhanced_packets = 0
        offset = 0
        total_len = len(content)
        while offset + 12 <= total_len and blocks < MAX_PARSED_PACKETS:
            block_type, block_len = struct.unpack_from("<II", content, offset)
            if block_len < 12 or offset + block_len > total_len:
                break
            blocks += 1
            if block_type == 0x00000006:
                enhanced_packets += 1
            offset += block_len
        return {
            "format": "PCAPNG",
            "total_bytes": total_len,
            "blocks_parsed": blocks,
            "packet_count": enhanced_packets,
            "truncated": blocks >= MAX_PARSED_PACKETS,
        }
    else:
        raise ValueError("Magic bytes tidak sesuai format PCAP atau PCAPNG.")

    ver_major, ver_minor, _thiszone, _sigfigs, snaplen, network = struct.unpack_from(
        f"{endian}HHIIII", content, 4
    )
    offset = 24
    packets = 0
    captured_bytes = 0
    total_len = len(content)
    while offset + 16 <= total_len and packets < MAX_PARSED_PACKETS:
        _ts_sec, _ts_usec, incl_len, _orig_len = struct.unpack_from(f"{endian}IIII", content, offset)
        offset += 16
        if incl_len > snaplen + 65536 or offset + incl_len > total_len:
            break
        packets += 1
        captured_bytes += incl_len
        offset += incl_len

    return {
        "format": fmt_name,
        "version": f"{ver_major}.{ver_minor}",
        "snaplen": snaplen,
        "link_type": network,
        "packet_count": packets,
        "captured_payload_bytes": captured_bytes,
        "total_bytes": total_len,
        "truncated": packets >= MAX_PARSED_PACKETS,
    }


def parse_nmap_xml(content: bytes) -> dict:
    """Parse Nmap XML strictly via defusedxml (blocks DTD/XXE/network entities)."""
    if not content or b"\x00" in content[:4096]:
        raise ValueError("Konten XML tidak valid.")
    try:
        root = DefusedET.fromstring(content)
    except (DefusedXmlException, DefusedET.ParseError) as exc:
        raise ValueError(f"XML ditolak atau tidak valid: {type(exc).__name__}") from exc

    if root.tag != "nmaprun":
        raise ValueError("Dokumen XML bukan output Nmap (<nmaprun> tidak ditemukan).")

    hosts_summary: list[dict] = []
    for host_el in root.findall("host")[:200]:
        addr_el = host_el.find("address")
        addr = addr_el.attrib.get("addr", "unknown") if addr_el is not None else "unknown"
        status_el = host_el.find("status")
        state = status_el.attrib.get("state", "unknown") if status_el is not None else "unknown"
        ports_list: list[dict] = []
        ports_el = host_el.find("ports")
        if ports_el is not None:
            for port_el in ports_el.findall("port")[:100]:
                p_state_el = port_el.find("state")
                svc_el = port_el.find("service")
                ports_list.append(
                    {
                        "port": port_el.attrib.get("portid", ""),
                        "protocol": port_el.attrib.get("protocol", ""),
                        "state": p_state_el.attrib.get("state", "") if p_state_el is not None else "",
                        "service": svc_el.attrib.get("name", "") if svc_el is not None else "",
                    }
                )
        hosts_summary.append({"address": addr, "state": state, "ports": ports_list})

    return {
        "scanner": root.attrib.get("scanner", "nmap"),
        "version": root.attrib.get("version", ""),
        "startstr": root.attrib.get("startstr", ""),
        "host_count": len(hosts_summary),
        "hosts": hosts_summary,
        "safety_note": "Passive Nmap XML import only — NEXUS does not execute network scans.",
    }


@router.post("/pcap", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
async def import_pcap(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    original_name = Path(file.filename or "capture.pcap").name
    ext = Path(original_name).suffix.lower()
    if ext not in {".pcap", ".pcapng"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hanya file .pcap atau .pcapng yang diizinkan.")

    content = await file.read(MAX_PCAP_BYTES + 1)
    if len(content) > MAX_PCAP_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Ukuran PCAP maksimal 5 MB.")
    try:
        summary = parse_pcap_metadata(content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    checksum = hashlib.sha256(content).hexdigest()
    art = ImportedArtifact(
        user_id=user.id,
        artifact_type="pcap_meta",
        original_filename=original_name[:255],
        parsed_summary_json=json.dumps(summary, ensure_ascii=False),
        sha256_checksum=checksum,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    log_audit(
        db,
        action="imports.pcap_parsed",
        actor_user_id=user.id,
        resource_type="imported_artifact",
        resource_id=str(art.id),
        metadata={"packet_count": summary.get("packet_count", 0)},
        ip_address=client_ip(request),
    )
    return {
        "id": art.id,
        "artifact_type": art.artifact_type,
        "original_filename": art.original_filename,
        "sha256_checksum": art.sha256_checksum,
        "summary": summary,
        "created_at": art.created_at.isoformat() if art.created_at else "",
    }


@router.post("/nmap-xml", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
async def import_nmap_xml(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    original_name = Path(file.filename or "scan.xml").name
    ext = Path(original_name).suffix.lower()
    if ext != ".xml":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Hanya file Nmap .xml yang diizinkan.")

    content = await file.read(MAX_NMAP_XML_BYTES + 1)
    if len(content) > MAX_NMAP_XML_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Ukuran XML maksimal 2 MB.")
    try:
        summary = parse_nmap_xml(content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    checksum = hashlib.sha256(content).hexdigest()
    art = ImportedArtifact(
        user_id=user.id,
        artifact_type="nmap_xml",
        original_filename=original_name[:255],
        parsed_summary_json=json.dumps(summary, ensure_ascii=False),
        sha256_checksum=checksum,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    log_audit(
        db,
        action="imports.nmap_xml_parsed",
        actor_user_id=user.id,
        resource_type="imported_artifact",
        resource_id=str(art.id),
        metadata={"host_count": summary.get("host_count", 0)},
        ip_address=client_ip(request),
    )
    return {
        "id": art.id,
        "artifact_type": art.artifact_type,
        "original_filename": art.original_filename,
        "sha256_checksum": art.sha256_checksum,
        "summary": summary,
        "created_at": art.created_at.isoformat() if art.created_at else "",
    }


@router.get("")
def list_imports(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    items = (
        db.query(ImportedArtifact)
        .filter(ImportedArtifact.user_id == user.id)
        .order_by(ImportedArtifact.id.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": a.id,
            "artifact_type": a.artifact_type,
            "original_filename": a.original_filename,
            "sha256_checksum": a.sha256_checksum,
            "summary": json.loads(a.parsed_summary_json or "{}"),
            "created_at": a.created_at.isoformat() if a.created_at else "",
        }
        for a in items
    ]


@router.get("/{artifact_id}")
def get_import_detail(
    artifact_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    art = (
        db.query(ImportedArtifact)
        .filter(ImportedArtifact.id == artifact_id, ImportedArtifact.user_id == user.id)
        .first()
    )
    if art is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artefak impor tidak ditemukan.")
    return {
        "id": art.id,
        "artifact_type": art.artifact_type,
        "original_filename": art.original_filename,
        "sha256_checksum": art.sha256_checksum,
        "summary": json.loads(art.parsed_summary_json or "{}"),
        "created_at": art.created_at.isoformat() if art.created_at else "",
    }
