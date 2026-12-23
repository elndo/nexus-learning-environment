"""Local-only synthetic SOC dataset, explainable alert and private triage history."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, log_audit, verify_csrf
from app.core.config import Settings, get_settings
from app.core.security import resolve_safe_child_path
from app.db.models import SecurityTriage, User
from app.db.session import get_db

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
    dataset_code: Literal["auth-ssh-bruteforce-v1"]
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
        parsed_time = datetime.strptime(groups["timestamp"], "%b %d %H:%M:%S").replace(year=2026)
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


def _build_alerts(events: list[dict]) -> list[dict]:
    by_source: dict[str, list[dict]] = {}
    for event in events:
        if event["kind"] == "auth_failure" and event["source_ip"]:
            by_source.setdefault(event["source_ip"], []).append(event)

    alerts: list[dict] = []
    for source_ip, failures in by_source.items():
        failures.sort(key=lambda event: event["timestamp"] or "")
        max_window: list[dict] = []
        for start_index, start_event in enumerate(failures):
            start_time = datetime.fromisoformat(start_event["timestamp"])
            window: list[dict] = []
            for candidate in failures[start_index:]:
                if datetime.fromisoformat(candidate["timestamp"]) - start_time <= timedelta(minutes=10):
                    window.append(candidate)
            if len(window) > len(max_window):
                max_window = window
        max_window_count = len(max_window)
        if max_window_count < 3:
            continue
        severity = "critical" if max_window_count >= 10 else "high" if max_window_count >= 5 else "medium"
        first_time = max_window[0]["timestamp"]
        last_time = max_window[-1]["timestamp"]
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
                f"The synthetic dataset contains {max_window_count} failed or invalid-user SSH events from {source_ip} "
                "within a 10-minute window. This crosses the educational threshold of 5 for high severity. "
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
        "alerts": _build_alerts(events),
    }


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
    dataset = build_dataset(settings)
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
