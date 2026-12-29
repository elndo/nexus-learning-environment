"""Local-only synthetic SOC dataset, explainable alert and private triage history."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import client_ip, enforce_rate_limit, get_current_user, log_audit, verify_csrf
from app.core.config import Settings, get_settings
from app.core.security import resolve_safe_child_path
from app.db.models import SecurityLogDataset, SecurityTriage, User
from app.db.session import get_db
from app.security_logs import LogImportError, PREVIEW_EVENT_LIMIT, parse_uploaded_log

router = APIRouter(prefix="/api/security", tags=["security"])

DATASET_CODE = "auth-ssh-bruteforce-v1"
DATASET_VERSION = "1.0"
DATASET_FILENAME = "sample-auth.log"
MITRE_REFERENCE = {
    "technique_id": "T1110",
    "name": "Brute Force",
    "tactic": "Credential Access",
    "description": "ATT&CK describes systematic/repetitive credential guessing. The local pattern is only a possible mapping, not proof of attacker intent.",
    "reference_url": "https://attack.mitre.org/techniques/T1110/",
    "source_version": "2.8",
    "source_last_modified": "2026-11-03",
    "verified_at": "2026-12-23",
}
SYSLOG_LINE = re.compile(
    r"^(?P<timestamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+sshd\[(?P<pid>\d+)\]:\s+(?P<message>.*)$"
)


class TriageCreateRequest(BaseModel):
    dataset_code: str = Field(pattern=r"^(auth-ssh-bruteforce-v1|import-[a-f0-9]{32})$", max_length=64)
    alert_id: str = Field(min_length=1, max_length=120)
    scope_acknowledged: bool
    analyst_assessment: Literal["potential", "not_supported", "inconclusive"]
    mitre_assessment: Literal["possible", "not_indicated", "needs_review"]
    analyst_notes: str = Field(default="", max_length=8000)


def _parse_auth_log(raw_text: str) -> list[dict]:
    events: list[dict] = []
    for line_number, raw in enumerate(raw_text.splitlines(), start=1):
        if not raw.strip() or raw.startswith("#"):
            continue
        match = SYSLOG_LINE.match(raw)
        event_id = f"auth-{line_number:04d}"
        if not match:
            events.append({
                "event_id": event_id,
                "timestamp": None,
                "host": None,
                "pid": None,
                "kind": "unparsed",
                "username": None,
                "source_ip": None,
                "source_port": None,
                "message": "Format baris tidak dikenali",
                "raw": raw,
            })
            continue

        groups = match.groupdict()
        message = groups["message"]
        kind = "accepted_login" if message.startswith("Accepted ") else (
            "auth_failure" if message.startswith("Invalid user ") or message.startswith("Failed password ") else "other"
        )
        username_match = re.search(r"(?:for (?:invalid user )?|Invalid user )(\S+)", message)
        source_match = re.search(r"from ([\d.]+) port (\d+)", message)
        parsed_time = datetime.strptime(
            f"{groups['timestamp']} 2026", "%b %d %H:%M:%S %Y"
        )
        events.append({
            "event_id": event_id,
            "timestamp": parsed_time.isoformat(timespec="seconds"),
            "host": groups["host"],
            "pid": groups["pid"],
            "kind": kind,
            "username": username_match.group(1) if username_match else None,
            "source_ip": source_match.group(1) if source_match else None,
            "source_port": source_match.group(2) if source_match else None,
            "message": message,
            "raw": raw,
        })
    return events


def _build_alerts(events: list[dict], source_label: str = "synthetic dataset") -> list[dict]:
    by_source: dict[str, list[dict]] = {}
    for event in events:
        if event["kind"] == "auth_failure" and event["source_ip"]:
            by_source.setdefault(event["source_ip"], []).append(event)

    alerts: list[dict] = []
    for source_ip, failures in by_source.items():
        failures.sort(key=lambda event: event["timestamp"] or "")
        parsed_times = [datetime.fromisoformat(event["timestamp"]) for event in failures]
        left = 0
        best_left = 0
        best_right = -1
        for right, event_time in enumerate(parsed_times):
            while event_time - parsed_times[left] > timedelta(minutes=10):
                left += 1
            if right - left > best_right - best_left:
                best_left, best_right = left, right
        max_window = failures[best_left : best_right + 1]
        max_window_count = len(max_window)
        if max_window_count < 3:
            continue
        severity = "critical" if max_window_count >= 10 else "high" if max_window_count >= 5 else "medium"
        first_time = max_window[0]["timestamp"]
        last_time = max_window[-1]["timestamp"]
        threshold_name = "critical" if max_window_count >= 10 else "high" if max_window_count >= 5 else "medium"
        alerts.append({
            "alert_id": f"auth-failure-burst-{source_ip}",
            "title": f"Repeated SSH authentication failures from {source_ip}",
            "severity": severity,
            "status": "needs_review",
            "source_ip": source_ip,
            "failure_count": max_window_count,
            "first_event_at": first_time,
            "last_event_at": last_time,
            "event_ids": [event["event_id"] for event in max_window],
            "reasoning": (
                f"The {source_label} contains {max_window_count} failed or invalid-user SSH events from {source_ip} "
                f"within a 10-minute window. This crosses the educational threshold for {threshold_name} severity. "
                "It indicates a repeated-authentication pattern; it does not establish malicious intent or compromise."
            ),
            "mitre_candidates": [{**MITRE_REFERENCE, "confidence": "possible", "mapping_note": "Pattern is compatible with T1110; analyst confirmation is required."}],
        })
    return alerts


def build_dataset(settings: Settings) -> dict:
    try:
        path = resolve_safe_child_path(settings.lab_files_dir, DATASET_FILENAME)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Path dataset lokal tidak valid.") from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Dataset auth.log sintetis tidak tersedia.")
    events = _parse_auth_log(path.read_text(encoding="utf-8"))
    return {
        "dataset_code": DATASET_CODE,
        "version": DATASET_VERSION,
        "description": "Synthetic SSH auth.log for defensive training; includes RFC 5737 documentation addresses.",
        "events": events,
        "alerts": _build_alerts(events, "synthetic dataset"),
    }


def _serialize_import(record: SecurityLogDataset) -> dict:
    return {
        "id": record.id,
        "dataset_code": record.dataset_code,
        "original_filename": record.original_filename,
        "source_format": record.source_format,
        "size_bytes": record.size_bytes,
        "sha256_checksum": record.sha256_checksum,
        "line_count": record.line_count,
        "event_count": record.event_count,
        "unparsed_count": record.unparsed_count,
        "summary": _loads(record.summary_json),
        "created_at": record.created_at.isoformat(),
    }


def _load_import(record: SecurityLogDataset, user: User, settings: Settings) -> dict:
    if record.user_id != user.id:
        raise HTTPException(status_code=404, detail="Dataset impor tidak ditemukan.")
    storage_dir = settings.evidence_dir / "security-logs"
    try:
        path = resolve_safe_child_path(storage_dir, record.stored_filename)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Path internal dataset tidak valid.") from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File dataset tidak ditemukan di penyimpanan lokal.")
    try:
        with path.open("rb") as source:
            content = source.read(settings.max_security_log_bytes + 1)
    except OSError as exc:
        raise HTTPException(status_code=404, detail="File dataset tidak dapat dibaca.") from exc
    if len(content) > settings.max_security_log_bytes:
        raise HTTPException(status_code=409, detail="File dataset melewati batas proses saat dibuka kembali.")
    if len(content) != record.size_bytes:
        raise HTTPException(status_code=409, detail="Ukuran file dataset berubah setelah import.")
    try:
        parsed = parse_uploaded_log(content, record.original_filename, settings.max_security_log_bytes)
    except LogImportError as exc:
        raise HTTPException(status_code=409, detail="Dataset tersimpan tidak dapat diproses ulang.") from exc
    if parsed["sha256_checksum"] != record.sha256_checksum:
        raise HTTPException(status_code=409, detail="Checksum file dataset tidak sesuai dengan metadata import.")
    return {
        "dataset_code": record.dataset_code,
        "version": "import-1",
        "description": f"User-owned local import: {record.original_filename}; parser {record.source_format}.",
        "source_format": record.source_format,
        "events": parsed["events"],
        "alerts": _build_alerts(parsed["events"], "imported local log"),
        "import": _serialize_import(record),
    }


def _read_upload(file: UploadFile, settings: Settings) -> tuple[bytes, dict]:
    original_name = file.filename or ""
    try:
        content = file.file.read(settings.max_security_log_bytes + 1)
    except OSError as exc:
        raise HTTPException(status_code=400, detail="File upload tidak dapat dibaca.") from exc
    try:
        parsed = parse_uploaded_log(content, original_name, settings.max_security_log_bytes)
    except LogImportError as exc:
        code = status.HTTP_413_CONTENT_TOO_LARGE if exc.code == "file_too_large" else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=str(exc)) from exc
    return content, parsed


def _loads(value: str):
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return []


def _serialize_triage(record: SecurityTriage, include_details: bool = False) -> dict:
    result = {
        "id": record.id,
        "dataset_code": record.dataset_code,
        "dataset_version": record.dataset_version,
        "alert_id": record.alert_id,
        "severity": record.severity,
        "status": record.status,
        "analyst_assessment": record.analyst_assessment,
        "mitre_assessment": record.mitre_assessment,
        "scope_acknowledged": record.scope_acknowledged,
        "created_at": record.created_at.isoformat(),
    }
    if include_details:
        result.update({
            "alert": _loads(record.alert_snapshot_json),
            "evidence_events": _loads(record.evidence_events_json),
            "analyst_notes": record.analyst_notes,
        })
    return result


@router.get("/datasets/{dataset_code}")
def get_security_dataset(dataset_code: str, settings: Settings = Depends(get_settings)) -> dict:
    if dataset_code != DATASET_CODE:
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan.")
    return build_dataset(settings)


@router.post("/imports/preview", dependencies=[Depends(verify_csrf)])
def preview_log_import(request: Request, file: UploadFile = File(...), settings: Settings = Depends(get_settings), user: User = Depends(get_current_user)) -> dict:
    enforce_rate_limit(request, f"security-log-preview:{user.id}", limit=20)
    _content, parsed = _read_upload(file, settings)
    return {
        "source_format": parsed["source_format"],
        "original_filename": parsed["original_filename"],
        "size_bytes": parsed["size_bytes"],
        "sha256_checksum": parsed["sha256_checksum"],
        "line_count": parsed["line_count"],
        "event_count": parsed["event_count"],
        "unparsed_count": parsed["unparsed_count"],
        "summary": parsed["summary"],
        "alerts": _build_alerts(parsed["events"], "uploaded local log"),
        "events": parsed["preview_events"],
        "preview_event_limit": PREVIEW_EVENT_LIMIT,
        "is_truncated": parsed["event_count"] > PREVIEW_EVENT_LIMIT,
        "supported_formats": ["Linux auth.log / RFC3164-style syslog", "NEXUS JSONL event schema"],
    }


@router.post("/imports", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def import_log(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user), settings: Settings = Depends(get_settings)) -> dict:
    enforce_rate_limit(request, f"security-log-import:{user.id}", limit=10)
    content, parsed = _read_upload(file, settings)
    storage_dir = settings.evidence_dir / "security-logs"
    storage_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}.log"
    try:
        path = resolve_safe_child_path(storage_dir, stored_filename)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail="Path penyimpanan internal tidak valid.") from exc
    created_file = False
    try:
        with path.open("xb") as output:
            created_file = True
            output.write(content)
        record = SecurityLogDataset(
            user_id=user.id,
            dataset_code=f"import-{uuid.uuid4().hex}",
            original_filename=parsed["original_filename"],
            stored_filename=stored_filename,
            source_format=parsed["source_format"],
            size_bytes=parsed["size_bytes"],
            sha256_checksum=parsed["sha256_checksum"],
            line_count=parsed["line_count"],
            event_count=parsed["event_count"],
            unparsed_count=parsed["unparsed_count"],
            summary_json=json.dumps(parsed["summary"], ensure_ascii=False),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        if created_file:
            path.unlink(missing_ok=True)
        raise
    log_audit(db, "security.log_imported", user.id, "security_log_dataset", str(record.id), {"dataset_code": record.dataset_code, "source_format": record.source_format, "size_bytes": record.size_bytes}, client_ip(request))
    dataset = _load_import(record, user, settings)
    return {**_serialize_import(record), "alerts": dataset["alerts"], "preview_events": parsed["preview_events"], "preview_event_limit": PREVIEW_EVENT_LIMIT, "is_truncated": record.event_count > PREVIEW_EVENT_LIMIT}


@router.get("/imports")
def list_log_imports(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    records = db.query(SecurityLogDataset).filter(SecurityLogDataset.user_id == user.id).order_by(SecurityLogDataset.created_at.desc(), SecurityLogDataset.id.desc()).limit(100).all()
    return [_serialize_import(record) for record in records]


@router.get("/imports/{dataset_id}")
def get_log_import(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user), settings: Settings = Depends(get_settings)) -> dict:
    record = db.query(SecurityLogDataset).filter(SecurityLogDataset.id == dataset_id, SecurityLogDataset.user_id == user.id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset impor tidak ditemukan.")
    dataset = _load_import(record, user, settings)
    return {**dataset, "is_truncated": len(dataset["events"]) > PREVIEW_EVENT_LIMIT}


@router.get("/imports/{dataset_id}/export")
def export_log_import(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user), settings: Settings = Depends(get_settings)) -> Response:
    dataset = get_log_import(dataset_id, db, user, settings)
    body = json.dumps(dataset, ensure_ascii=False, indent=2)
    return Response(content=body, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="nexus-log-dataset-{dataset_id}.json"', "X-Content-Type-Options": "nosniff"})


def _dataset_for_triage(dataset_code: str, settings: Settings, db: Session, user: User) -> dict:
    if dataset_code == DATASET_CODE:
        return build_dataset(settings)
    if not dataset_code.startswith("import-"):
        raise HTTPException(status_code=404, detail="Dataset tidak ditemukan.")
    record = db.query(SecurityLogDataset).filter(SecurityLogDataset.dataset_code == dataset_code, SecurityLogDataset.user_id == user.id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Dataset impor tidak ditemukan.")
    return _load_import(record, user, settings)


@router.post("/triages", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def create_triage(
    payload: TriageCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    if not payload.scope_acknowledged:
        raise HTTPException(status_code=400, detail="Konfirmasi defensive scope wajib sebelum menyimpan triage.")
    dataset = _dataset_for_triage(payload.dataset_code, settings, db, user)
    alert = next((item for item in dataset["alerts"] if item["alert_id"] == payload.alert_id), None)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert tidak ditemukan pada dataset tersebut.")
    evidence_ids = set(alert["event_ids"])
    evidence = [event for event in dataset["events"] if event["event_id"] in evidence_ids]
    record = SecurityTriage(
        user_id=user.id,
        dataset_code=dataset["dataset_code"],
        dataset_version=dataset["version"],
        alert_id=alert["alert_id"],
        severity=alert["severity"],
        status="reviewed",
        alert_snapshot_json=json.dumps(alert, ensure_ascii=False),
        evidence_events_json=json.dumps(evidence, ensure_ascii=False),
        analyst_assessment=payload.analyst_assessment,
        mitre_assessment=payload.mitre_assessment,
        analyst_notes=payload.analyst_notes.strip(),
        scope_acknowledged=True,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    log_audit(
        db,
        action="security.triage_saved",
        actor_user_id=user.id,
        resource_type="security_triage",
        resource_id=str(record.id),
        metadata={"dataset_code": dataset["dataset_code"], "alert_id": alert["alert_id"]},
        ip_address=client_ip(request),
    )
    return _serialize_triage(record, include_details=True)


@router.get("/triages")
def list_triages(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    records = (
        db.query(SecurityTriage)
        .filter(SecurityTriage.user_id == user.id)
        .order_by(SecurityTriage.created_at.desc(), SecurityTriage.id.desc())
        .limit(100)
        .all()
    )
    return [_serialize_triage(record) for record in records]


@router.get("/triages/{triage_id}")
def get_triage(triage_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    record = db.query(SecurityTriage).filter(SecurityTriage.id == triage_id, SecurityTriage.user_id == user.id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Triage tidak ditemukan.")
    return _serialize_triage(record, include_details=True)
