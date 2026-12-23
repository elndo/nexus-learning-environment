"""Virtual Lab Center API: catalog, lab file downloads, attempt rubric/checklist, secure evidence uploads, and IPv4 subnetting helper."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, get_user_role_names, log_audit, verify_csrf
from app.core.config import Settings, get_settings
from app.core.security import resolve_safe_child_path
from app.db.models import Lab, LabAttempt, LabEvidence, Skill, SkillAssessment, User
from app.db.session import get_db

router = APIRouter(prefix="/api", tags=["labs"])

# TODO(security): Integrate optional local antivirus/CDR scanning if deploying for untrusted multi-user uploads.
ALLOWED_EVIDENCE_EXTS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".log": "text/plain",
    ".cfg": "text/plain",
    ".conf": "text/plain",
    ".rsc": "text/plain",
    ".xml": "application/xml",
    ".pcap": "application/octet-stream",
    ".pcapng": "application/octet-stream",
}

ALLOWED_LAB_TEMPLATE_FILES = {
    "mikrotik-chr-lab-baseline.rsc",
    "ubuntu-netplan-lab.yaml",
    "sample-auth.log",
    "switch-vlan-stp-baseline.txt",
    "routing-static-ospf-baseline.txt",
    "vlsm-exercise.csv",
    "wireshark-capture-guide.txt",
    "nmap-authorized-scope.txt",
    "nmap-synthetic-interpretation.xml",
    "nexus-synthetic-icmp.pcap",
    "web-security-case-fixtures.json",
}

LAB_TEMPLATE_FILES_BY_SLUG = {
    "isolated-chr-ubuntu-baseline": ["mikrotik-chr-lab-baseline.rsc", "ubuntu-netplan-lab.yaml"],
    "soc-ssh-bruteforce-triage": ["sample-auth.log"],
    "ipv4-subnetting-vlsm": ["vlsm-exercise.csv"],
    "vlan-trunk-stp-basics": ["switch-vlan-stp-baseline.txt"],
    "static-routing-ospf-single-area": ["routing-static-ospf-baseline.txt"],
    "dhcp-dns-nat-services": ["mikrotik-chr-lab-baseline.rsc", "ubuntu-netplan-lab.yaml"],
    "linux-ssh-firewall-logs": ["ubuntu-netplan-lab.yaml"],
    "wireshark-dns-tcp-dhcp": ["wireshark-capture-guide.txt"],
    "nmap-authorized-lab-subnet": ["nmap-authorized-scope.txt"],
    "blue-linux-auth-log": ["sample-auth.log"],
    "blue-failed-login-investigation": ["sample-auth.log"],
    "blue-event-correlation": ["sample-auth.log"],
    "blue-network-traffic-analysis": ["nexus-synthetic-icmp.pcap"],
    "netsec-nmap-interpretation": ["nmap-synthetic-interpretation.xml"],
    "netsec-pcap-investigation": ["nexus-synthetic-icmp.pcap"],
    "web-authentication-testing": ["web-security-case-fixtures.json"],
    "web-authorization-testing": ["web-security-case-fixtures.json"],
    "web-input-validation": ["web-security-case-fixtures.json"],
    "web-xss-demo": ["web-security-case-fixtures.json"],
    "web-sqli-demo": ["web-security-case-fixtures.json"],
    "web-file-upload-security": ["web-security-case-fixtures.json"],
    "web-session-security": ["web-security-case-fixtures.json"],
    "web-security-misconfiguration": ["web-security-case-fixtures.json"],
}


class LabAttemptUpdateRequest(BaseModel):
    safety_acknowledged: bool = False
    checklist_state: dict[str, bool] = Field(default_factory=dict)
    rubric_scores: dict[str, int] = Field(default_factory=dict)
    self_notes: str = Field(default="", max_length=10000)
    mark_completed: bool = False

    @field_validator("rubric_scores")
    @classmethod
    def _validate_score_map(cls, value: dict[str, int]) -> dict[str, int]:
        if len(value) > 20 or any(not key.strip() or len(key) > 120 or score < 0 or score > 100 for key, score in value.items()):
            raise ValueError("Skor rubric harus memakai kriteria valid dan nilai 0–100.")
        return value


class SubnetCalcRequest(BaseModel):
    cidr: str = Field(min_length=7, max_length=20)


class VlsmSubnetRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    required_hosts: int = Field(ge=1, le=65534)


class VlsmCalcRequest(BaseModel):
    network_cidr: str = Field(min_length=7, max_length=20)
    subnets: list[VlsmSubnetRequest] = Field(min_length=1, max_length=32)


def _loads(raw: str, fallback):
    try:
        return json.loads(raw) if raw else fallback
    except (ValueError, TypeError):
        return fallback


def _validate_evidence_magic(ext: str, content: bytes) -> bool:
    if not content:
        return False
    if ext == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {".jpg", ".jpeg"}:
        return content.startswith(b"\xff\xd8\xff")
    if ext == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext == ".pdf":
        return content.startswith(b"%PDF-")
    if ext == ".pcap":
        return content[:4] in {b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d"}
    if ext == ".pcapng":
        return content.startswith(b"\x0a\x0d\x0d\x0a")
    if ext in {".txt", ".log", ".cfg", ".conf", ".rsc", ".xml"}:
        # Reject binary null bytes for plain text / config / XML evidence
        return b"\x00" not in content[:4096]
    return False


def _serialize_lab(lab: Lab) -> dict:
    return {
        "lab_code": lab.lab_code,
        "slug": lab.slug,
        "title": lab.title,
        "domain": lab.domain,
        "level": lab.level,
        "estimated_minutes": lab.estimated_minutes,
        "summary": lab.summary,
        "prerequisites": _loads(lab.prerequisites_json, []),
        "objectives": _loads(lab.objectives_json, []),
        "software_requirements": _loads(lab.software_requirements_json, []),
        "starting_configuration": _loads(lab.starting_configuration_json, []),
        "diagram_kind": lab.diagram_kind,
        "ip_table": _loads(lab.ip_table_json, []),
        "trust_boundary": lab.trust_boundary,
        "safety_note": lab.safety_note,
        "steps": _loads(lab.steps_json, []),
        "troubleshooting": _loads(lab.troubleshooting_json, []),
        "reset_steps": _loads(lab.reset_steps_json, []),
        "checklist": _loads(lab.checklist_json, []),
        "evidence_requirements": _loads(lab.evidence_requirements_json, []),
        "verification": _loads(lab.verification_json, []),
        "rubric": _loads(lab.rubric_json, []),
        "references": _loads(lab.references_json, []),
        "mitre_techniques": _loads(lab.mitre_techniques_json, []),
        "screenshot_status": lab.screenshot_status,
        "is_isolated_security_lab": lab.is_isolated_security_lab,
        "status": lab.status,
        "version": lab.version,
        "template_files": LAB_TEMPLATE_FILES_BY_SLUG.get(lab.slug, []),
    }


@router.get("/labs")
def list_labs(db: Session = Depends(get_db)) -> list[dict]:
    labs = db.query(Lab).order_by(Lab.id).all()
    return [_serialize_lab(lab) for lab in labs]


@router.get("/labs/{slug}")
def get_lab(slug: str, db: Session = Depends(get_db)) -> dict:
    lab = db.query(Lab).filter(Lab.slug == slug).first()
    if lab is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lab tidak ditemukan.")
    return _serialize_lab(lab)


@router.get("/lab-files/{filename}")
def download_lab_template(
    filename: str,
    settings: Settings = Depends(get_settings),
):
    if filename not in ALLOWED_LAB_TEMPLATE_FILES:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File lab tidak ditemukan.")
    try:
        path = resolve_safe_child_path(settings.lab_files_dir, filename)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nama file tidak valid.") from exc
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File tidak tersedia di disk.")
    media_type = {".pcap": "application/vnd.tcpdump.pcap", ".xml": "application/xml", ".json": "application/json"}.get(path.suffix.lower(), "text/plain; charset=utf-8")
    return FileResponse(
        path,
        media_type=media_type,
        filename=filename,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/labs/{slug}/attempt")
def get_lab_attempt(
    slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    lab = db.query(Lab).filter(Lab.slug == slug).first()
    if lab is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lab tidak ditemukan.")
    att = db.query(LabAttempt).filter(LabAttempt.lab_id == lab.id, LabAttempt.user_id == user.id).first()
    if att is None:
        return {
            "exists": False,
            "status": "not_started",
            "safety_acknowledged": False,
            "checklist_state": {},
            "rubric_scores": {},
            "self_notes": "",
            "score_percent": None,
            "evidence": [],
        }
    evs = db.query(LabEvidence).filter(LabEvidence.attempt_id == att.id).order_by(LabEvidence.id.desc()).all()
    return {
        "exists": True,
        "status": att.status,
        "safety_acknowledged": att.safety_acknowledged,
        "checklist_state": _loads(att.checklist_state_json, {}),
        "rubric_scores": _loads(att.rubric_scores_json, {}),
        "self_notes": att.self_notes,
        "score_percent": att.score_percent,
        "evidence": [
            {
                "id": e.id,
                "original_filename": e.original_filename,
                "mime_type": e.mime_type,
                "size_bytes": e.size_bytes,
                "sha256_checksum": e.sha256_checksum,
                "caption": e.caption,
                "uploaded_at": e.uploaded_at.isoformat() if e.uploaded_at else "",
            }
            for e in evs
        ],
    }


@router.put("/labs/{slug}/attempt", dependencies=[Depends(verify_csrf)])
def update_lab_attempt(
    slug: str,
    payload: LabAttemptUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    lab = db.query(Lab).filter(Lab.slug == slug).first()
    if lab is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lab tidak ditemukan.")

    att = db.query(LabAttempt).filter(LabAttempt.lab_id == lab.id, LabAttempt.user_id == user.id).first()
    if att is None:
        att = LabAttempt(lab_id=lab.id, user_id=user.id)
        db.add(att)

    rubric = _loads(lab.rubric_json, [])
    weighted_sum = 0.0
    weight_total = 0.0
    sanitized_rubric: dict[str, int] = {}
    for r in rubric:
        crit = r.get("criterion", "")
        w = float(r.get("weightPercent", 0))
        if crit in payload.rubric_scores:
            val = max(0, min(100, int(payload.rubric_scores[crit])))
            sanitized_rubric[crit] = val
            weighted_sum += val * w
            weight_total += w
    computed_score = round(weighted_sum / weight_total) if weight_total > 0 else None

    if payload.mark_completed:
        criteria = {r.get("criterion", "") for r in rubric if r.get("criterion")}
        if not payload.safety_acknowledged:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Konfirmasi batas keselamatan lab wajib dicentang sebelum menyelesaikan lab.")
        if not criteria or not criteria.issubset(sanitized_rubric) or computed_score is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nilai semua kriteria rubric diperlukan sebelum lab dinilai selesai.")

    att.safety_acknowledged = payload.safety_acknowledged
    att.checklist_state_json = json.dumps(payload.checklist_state, ensure_ascii=False)
    att.rubric_scores_json = json.dumps(sanitized_rubric, ensure_ascii=False)
    att.self_notes = payload.self_notes
    att.score_percent = computed_score
    if payload.mark_completed:
        att.status = "completed"
        att.completed_at = datetime.now(timezone.utc)
    db.commit()

    if payload.mark_completed:
        skill = db.query(Skill).filter(Skill.domain == lab.domain).first()
        if skill is None and lab.is_isolated_security_lab:
            skill = db.query(Skill).filter(Skill.slug == "soc-triage").first()
        if skill:
            assessment = db.query(SkillAssessment).filter(
                SkillAssessment.skill_id == skill.id,
                SkillAssessment.user_id == user.id,
                SkillAssessment.source_type == "lab_rubric",
                SkillAssessment.source_id == lab.lab_code,
            ).first()
            if assessment is None:
                assessment = SkillAssessment(skill_id=skill.id, user_id=user.id, source_type="lab_rubric", source_id=lab.lab_code, score_percent=computed_score, evidence_note="")
                db.add(assessment)
            assessment.score_percent = computed_score
            assessment.evidence_note = f"Rubric scored for {lab.lab_code} ({lab.title}); checklist claims are not independent execution proof."
            db.commit()

    return get_lab_attempt(slug, db, user)


@router.post("/labs/{slug}/evidence", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
async def upload_lab_evidence(
    slug: str,
    request: Request,
    file: UploadFile = File(...),
    caption: str = Form(default=""),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    lab = db.query(Lab).filter(Lab.slug == slug).first()
    if lab is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lab tidak ditemukan.")

    att = db.query(LabAttempt).filter(LabAttempt.lab_id == lab.id, LabAttempt.user_id == user.id).first()
    if att is None or not att.safety_acknowledged:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Centang dan simpan konfirmasi batas keselamatan lab sebelum mengunggah evidence.",
        )

    original_name = Path(file.filename or "evidence.txt").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EVIDENCE_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tipe file '{ext or 'tanpa ekstensi'}' tidak diizinkan.",
        )

    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Ukuran file melebihi batas maksimum {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )
    if not _validate_evidence_magic(ext, content):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Isi file tidak sesuai dengan format ekstensi yang diklaim.",
        )

    stored_name = f"{uuid.uuid4().hex}{ext}"
    settings.evidence_dir.mkdir(parents=True, exist_ok=True)
    dest = resolve_safe_child_path(settings.evidence_dir, stored_name)
    dest.write_bytes(content)

    checksum = hashlib.sha256(content).hexdigest()
    ev = LabEvidence(
        attempt_id=att.id,
        user_id=user.id,
        original_filename=original_name[:255],
        stored_filename=stored_name,
        mime_type=ALLOWED_EVIDENCE_EXTS[ext],
        size_bytes=len(content),
        sha256_checksum=checksum,
        caption=caption.strip()[:300],
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)

    log_audit(
        db,
        action="lab.evidence_uploaded",
        actor_user_id=user.id,
        resource_type="lab_evidence",
        resource_id=str(ev.id),
        metadata={"lab_code": lab.lab_code, "size_bytes": ev.size_bytes, "ext": ext},
        ip_address=client_ip(request),
    )
    return {
        "id": ev.id,
        "original_filename": ev.original_filename,
        "mime_type": ev.mime_type,
        "size_bytes": ev.size_bytes,
        "sha256_checksum": ev.sha256_checksum,
        "caption": ev.caption,
    }


@router.get("/evidence/{evidence_id}/download")
def download_evidence(
    evidence_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    ev = db.query(LabEvidence).filter(LabEvidence.id == evidence_id).first()
    if ev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence tidak ditemukan.")
    roles = get_user_role_names(user)
    if ev.user_id != user.id and "admin" not in roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tidak diizinkan mengunduh evidence pengguna lain.")

    try:
        path = resolve_safe_child_path(settings.evidence_dir, ev.stored_filename)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Path evidence tidak valid.") from exc
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File evidence tidak ditemukan di disk.")

    safe_dl_name = Path(ev.original_filename).name.replace('"', "")
    return FileResponse(
        path,
        media_type=ev.mime_type,
        filename=safe_dl_name,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_dl_name}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/subnet/calculate")
def calculate_ipv4_subnet(payload: SubnetCalcRequest) -> dict:
    """Safe pure-Python IPv4 CIDR calculator (no shell exec)."""
    try:
        net = ipaddress.IPv4Network(payload.cidr.strip(), strict=False)
    except (ipaddress.AddressValueError, ipaddress.NetmaskValueError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Format IPv4 CIDR tidak valid (contoh: 10.10.20.0/26).",
        ) from exc

    hosts = list(net.hosts()) if net.num_addresses <= 65536 else []
    first_usable = str(net.network_address + 1) if net.prefixlen <= 30 else str(net.network_address)
    last_usable = str(net.broadcast_address - 1) if net.prefixlen <= 30 else str(net.broadcast_address)
    usable_count = max(0, net.num_addresses - 2) if net.prefixlen <= 30 else net.num_addresses
    return {
        "network": str(net.network_address),
        "prefix_length": net.prefixlen,
        "netmask": str(net.netmask),
        "wildcard_mask": str(net.hostmask),
        "broadcast": str(net.broadcast_address),
        "first_usable": first_usable,
        "last_usable": last_usable,
        "total_addresses": net.num_addresses,
        "usable_hosts": usable_count,
        "sample_hosts": [str(h) for h in hosts[:4]],
    }


@router.post("/subnet/vlsm")
def calculate_vlsm(payload: VlsmCalcRequest) -> dict:
    """Allocate largest-first IPv4 subnets without executing external tools."""
    try:
        base = ipaddress.IPv4Network(payload.network_cidr.strip(), strict=False)
    except (ipaddress.AddressValueError, ipaddress.NetmaskValueError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Network IPv4 CIDR tidak valid.") from exc

    indexed: list[tuple[int, VlsmSubnetRequest, int, int]] = []
    for index, subnet in enumerate(payload.subnets):
        # Reserve network and broadcast addresses for conventional IPv4 LANs.
        prefix = 32 - (subnet.required_hosts + 2 - 1).bit_length()
        if prefix < base.prefixlen or prefix < 0:
            raise HTTPException(
                status_code=400,
                detail=f"Kebutuhan host '{subnet.name}' tidak muat dalam {base.with_prefixlen}.",
            )
        size = 1 << (32 - prefix)
        indexed.append((index, subnet, prefix, size))

    cursor = int(base.network_address)
    last = int(base.broadcast_address)
    allocations: list[dict | None] = [None] * len(indexed)
    for index, subnet, prefix, size in sorted(indexed, key=lambda item: (-item[3], item[0])):
        aligned = ((cursor + size - 1) // size) * size
        end = aligned + size - 1
        if end > last:
            raise HTTPException(status_code=400, detail="Kapasitas network induk tidak cukup untuk semua subnet.")
        network = ipaddress.IPv4Network((aligned, prefix))
        first = network.network_address + 1 if prefix <= 30 else network.network_address
        final = network.broadcast_address - 1 if prefix <= 30 else network.broadcast_address
        allocations[index] = {
            "name": subnet.name.strip(),
            "required_hosts": subnet.required_hosts,
            "network": network.with_prefixlen,
            "netmask": str(network.netmask),
            "first_usable": str(first),
            "last_usable": str(final),
            "broadcast": str(network.broadcast_address),
            "usable_hosts": max(0, network.num_addresses - 2),
        }
        cursor = end + 1

    return {"parent_network": base.with_prefixlen, "allocations": allocations}
