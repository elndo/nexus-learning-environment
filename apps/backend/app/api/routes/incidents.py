"""Persistent, user-scoped incident response workflow linked to saved SOC triage."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, log_audit, verify_csrf
from app.db.models import (
    INCIDENT_STAGES,
    Incident,
    IncidentAssessment,
    IncidentChecklist,
    IncidentEvidence,
    IncidentNote,
    IncidentReport,
    IncidentStatusHistory,
    IncidentTimelineEvent,
    LabEvidence,
    SecurityTriage,
    User,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/incidents", tags=["incident-response"])

STAGES = {
    "detection": {"label": "Detection", "goal": "Capture and validate the alert signal.", "items": [("signal", "Record detection signal and source"), ("scope", "Define authorized analysis scope")]},
    "triage": {"label": "Triage", "goal": "Classify impact, confidence, and urgency.", "items": [("classification", "Record incident classification"), ("priority", "Set severity and response priority")]},
    "investigation": {"label": "Investigation", "goal": "Gather and correlate evidence before drawing findings.", "items": [("evidence", "Review relevant evidence"), ("findings", "Document findings and uncertainty")]},
    "containment": {"label": "Containment", "goal": "Limit impact using an authorized, documented action.", "items": [("authorization", "Confirm action is authorized or explicitly simulated"), ("impact", "Record containment outcome or recommendation")]},
    "eradication": {"label": "Eradication", "goal": "Address the suspected cause without claiming unverified changes.", "items": [("cause", "Record suspected cause and confidence"), ("removal", "Record performed, simulated, or recommended remediation")]},
    "recovery": {"label": "Recovery", "goal": "Verify recovery signals and remaining risk.", "items": [("service", "Record service or lab recovery verification"), ("monitoring", "Record follow-up monitoring or limitation")]},
    "lessons_learned": {"label": "Lessons Learned", "goal": "Review response quality and define follow-up improvements.", "items": [("review", "Summarize response strengths and gaps"), ("actions", "Record owners or recommended follow-up actions")]},
}
RUBRIC = {
    "classification": "Ketepatan klasifikasi",
    "investigation": "Kualitas investigasi",
    "evidence": "Kualitas evidence",
    "containment": "Ketepatan containment",
    "recovery": "Verifikasi recovery",
    "lessons": "Lessons learned",
}


class CreateIncidentRequest(BaseModel):
    triage_id: int = Field(gt=0)
    title: str = Field(min_length=5, max_length=180)
    description: str = Field(default="", max_length=8000)
    severity: Literal["low", "medium", "high", "critical"] | None = None
    priority: Literal["p1", "p2", "p3", "p4"] = "p3"


class IncidentUpdate(BaseModel):
    severity: Literal["low", "medium", "high", "critical"] | None = None
    priority: Literal["p1", "p2", "p3", "p4"] | None = None
    investigation_findings: str | None = Field(default=None, max_length=12000)

    @model_validator(mode="after")
    def require_a_change(self):
        if all(getattr(self, name) is None for name in ("severity", "priority", "investigation_findings")):
            raise ValueError("Berikan setidaknya satu field untuk diperbarui.")
        return self


class ChecklistUpdate(BaseModel):
    is_checked: bool
    analyst_claim: str = Field(default="", max_length=4000)


class NoteCreate(BaseModel):
    stage: Literal[*INCIDENT_STAGES] | None = None
    note_kind: Literal["analyst", "finding", "action"] = "analyst"
    body: str = Field(min_length=1, max_length=12000)


class TimelineCreate(BaseModel):
    stage: Literal[*INCIDENT_STAGES]
    event_type: Literal["observation", "action", "decision", "verification"]
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=8000)
    occurred_at: datetime | None = None


class EvidenceCreate(BaseModel):
    stage: Literal[*INCIDENT_STAGES]
    source_type: Literal["triage_event", "lab_evidence"]
    source_reference: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=3, max_length=180)


class TransitionRequest(BaseModel):
    target_stage: Literal[*INCIDENT_STAGES]
    completion_statement: str = Field(min_length=20, max_length=4000)
    execution_type: Literal["performed", "simulated", "recommended", "not_applicable"]
    skip_reason: str = Field(default="", max_length=4000)
    exception_reason: str = Field(default="", max_length=4000)


class CloseRequest(BaseModel):
    completion_statement: str = Field(min_length=20, max_length=4000)
    execution_type: Literal["performed", "simulated", "recommended", "not_applicable"]
    exception_reason: str = Field(default="", max_length=4000)


class AssessmentItem(BaseModel):
    criterion_code: str
    score: int = Field(ge=0, le=4)
    feedback: str = Field(default="", max_length=4000)


class AssessmentRequest(BaseModel):
    items: list[AssessmentItem] = Field(min_length=6, max_length=6)

    @model_validator(mode="after")
    def require_all_criteria(self):
        codes = [item.criterion_code for item in self.items]
        if len(set(codes)) != len(RUBRIC) or set(codes) != set(RUBRIC):
            raise ValueError("Rubric harus memuat enam kriteria yang ditentukan tepat satu kali.")
        return self


def _owned_incident(db: Session, user: User, incident_id: int) -> Incident:
    incident = db.query(Incident).filter(Incident.id == incident_id, Incident.owner_user_id == user.id).first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident tidak ditemukan.")
    return incident


def _json(value: str):
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return {}


def _serialize(db: Session, incident: Incident, include_details: bool = False) -> dict:
    result = {
        "id": incident.id,
        "title": incident.title,
        "description": incident.description,
        "source_triage_id": incident.source_triage_id,
        "source_alert_id": incident.source_alert_id,
        "severity": incident.severity,
        "priority": incident.priority,
        "status": incident.status,
        "current_stage": incident.current_stage,
        "created_at": incident.created_at.isoformat(),
        "updated_at": incident.updated_at.isoformat(),
    }
    if include_details:
        result.update({
            "source_alert": _json(incident.source_alert_json),
            "investigation_findings": incident.investigation_findings,
            "stages": [
                {"code": code, **definition, "is_current": code == incident.current_stage,
                 "checklist": [{"id": item.id, "code": item.item_code, "label": item.label, "required": item.required, "is_checked": item.is_checked, "analyst_claim": item.analyst_claim, "checked_at": item.checked_at.isoformat() if item.checked_at else None}
                                for item in db.query(IncidentChecklist).filter(IncidentChecklist.incident_id == incident.id, IncidentChecklist.owner_user_id == incident.owner_user_id, IncidentChecklist.stage == code).order_by(IncidentChecklist.id).all()]}
                for code, definition in STAGES.items()
            ],
            "status_history": [_serialize_history(item) for item in db.query(IncidentStatusHistory).filter(IncidentStatusHistory.incident_id == incident.id, IncidentStatusHistory.owner_user_id == incident.owner_user_id).order_by(IncidentStatusHistory.created_at, IncidentStatusHistory.id).all()],
            "timeline": [_serialize_timeline(item) for item in db.query(IncidentTimelineEvent).filter(IncidentTimelineEvent.incident_id == incident.id, IncidentTimelineEvent.owner_user_id == incident.owner_user_id).order_by(IncidentTimelineEvent.occurred_at, IncidentTimelineEvent.id).all()],
            "evidence": [_serialize_evidence(item) for item in db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == incident.id, IncidentEvidence.owner_user_id == incident.owner_user_id).order_by(IncidentEvidence.created_at, IncidentEvidence.id).all()],
            "notes": [_serialize_note(item) for item in db.query(IncidentNote).filter(IncidentNote.incident_id == incident.id, IncidentNote.owner_user_id == incident.owner_user_id).order_by(IncidentNote.created_at, IncidentNote.id).all()],
            "assessment": [_serialize_assessment(item) for item in db.query(IncidentAssessment).filter(IncidentAssessment.incident_id == incident.id, IncidentAssessment.owner_user_id == incident.owner_user_id).order_by(IncidentAssessment.criterion_code).all()],
        })
    return result


def _serialize_history(item: IncidentStatusHistory) -> dict:
    return {"id": item.id, "from_stage": item.from_stage, "to_stage": item.to_stage, "transition_type": item.transition_type, "completion_statement": item.completion_statement, "execution_type": item.execution_type, "skip_reason": item.skip_reason, "exception_reason": item.exception_reason, "created_at": item.created_at.isoformat()}


def _serialize_timeline(item: IncidentTimelineEvent) -> dict:
    occurred_at = item.occurred_at
    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=timezone.utc)
    return {"id": item.id, "stage": item.stage, "event_type": item.event_type, "title": item.title, "description": item.description, "occurred_at": occurred_at.isoformat(), "created_at": item.created_at.isoformat()}


def _serialize_evidence(item: IncidentEvidence) -> dict:
    return {"id": item.id, "stage": item.stage, "source_type": item.source_type, "source_reference": item.source_reference, "lab_evidence_id": item.lab_evidence_id, "title": item.title, "evidence": _json(item.evidence_json), "created_at": item.created_at.isoformat()}


def _serialize_note(item: IncidentNote) -> dict:
    return {"id": item.id, "stage": item.stage, "note_kind": item.note_kind, "body": item.body, "created_at": item.created_at.isoformat(), "updated_at": item.updated_at.isoformat()}


def _serialize_assessment(item: IncidentAssessment) -> dict:
    return {"criterion_code": item.criterion_code, "criterion_label": item.criterion_label, "score": item.score, "feedback": item.feedback, "updated_at": item.updated_at.isoformat()}


def _timeline(db: Session, incident: Incident, stage: str, kind: str, title: str, description: str, occurred_at: datetime | None = None) -> IncidentTimelineEvent:
    timestamp = occurred_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)
    event = IncidentTimelineEvent(incident_id=incident.id, owner_user_id=incident.owner_user_id, stage=stage, event_type=kind, title=title, description=description, occurred_at=timestamp)
    db.add(event)
    return event


@router.get("/stages")
def get_stages() -> list[dict]:
    return [{"code": code, **definition} for code, definition in STAGES.items()]


@router.post("/from-triage", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def create_incident(payload: CreateIncidentRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    triage = db.query(SecurityTriage).filter(SecurityTriage.id == payload.triage_id, SecurityTriage.user_id == user.id).first()
    if triage is None:
        raise HTTPException(status_code=404, detail="Triase sumber tidak ditemukan.")
    if not triage.scope_acknowledged:
        raise HTTPException(status_code=400, detail="Triage sumber tidak memiliki konfirmasi scope.")
    existing = db.query(Incident).filter(Incident.owner_user_id == user.id, Incident.source_triage_id == triage.id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Incident untuk triase ini sudah dibuat.")
    alert = _json(triage.alert_snapshot_json)
    incident = Incident(owner_user_id=user.id, source_triage_id=triage.id, title=payload.title.strip(), description=payload.description.strip(), source_alert_id=triage.alert_id, source_alert_json=triage.alert_snapshot_json, severity=payload.severity or triage.severity, priority=payload.priority, status="open", current_stage="detection")
    db.add(incident)
    db.flush()
    for stage, definition in STAGES.items():
        for code, label in definition["items"]:
            db.add(IncidentChecklist(incident_id=incident.id, owner_user_id=user.id, stage=stage, item_code=code, label=label, required=True))
    db.add(IncidentStatusHistory(incident_id=incident.id, owner_user_id=user.id, from_stage=None, to_stage="detection", transition_type="created", completion_statement="Incident dibuat dari triase SOC tersimpan; belum ada tindakan teknis yang dinyatakan.", execution_type="not_applicable"))
    _timeline(db, incident, "detection", "observation", "Incident created from SOC triage", f"Source triage #{triage.id}; source alert {triage.alert_id}.")
    evidence_items = _json(triage.evidence_events_json)
    if isinstance(evidence_items, list):
        for event in evidence_items:
            db.add(IncidentEvidence(incident_id=incident.id, owner_user_id=user.id, stage="detection", source_type="triage_event", source_reference=str(event.get("event_id", "")), title=f"SOC event {event.get('event_id', '')}"[:180], evidence_json=json.dumps(event, ensure_ascii=False)))
    db.commit()
    db.refresh(incident)
    log_audit(db, action="incident.created_from_triage", actor_user_id=user.id, resource_type="incident", resource_id=str(incident.id), metadata={"triage_id": triage.id, "alert_id": alert.get("alert_id")}, ip_address=client_ip(request))
    return _serialize(db, incident, True)


@router.get("")
def list_incidents(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    records = db.query(Incident).filter(Incident.owner_user_id == user.id).order_by(Incident.updated_at.desc(), Incident.id.desc()).limit(200).all()
    return [_serialize(db, item) for item in records]


@router.get("/{incident_id}")
def get_incident(incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    return _serialize(db, _owned_incident(db, user, incident_id), True)


@router.patch("/{incident_id}", dependencies=[Depends(verify_csrf)])
def update_incident(incident_id: int, payload: IncidentUpdate, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident yang sudah ditutup tidak dapat diubah.")
    if payload.severity is not None:
        incident.severity = payload.severity
    if payload.priority is not None:
        incident.priority = payload.priority
    if payload.investigation_findings is not None:
        incident.investigation_findings = payload.investigation_findings.strip()
    incident.updated_at = datetime.now(timezone.utc)
    _timeline(db, incident, incident.current_stage, "decision", "Incident details updated", "Severity, priority, and/or findings updated by owner.")
    db.commit()
    db.refresh(incident)
    log_audit(db, "incident.updated", user.id, "incident", str(incident.id), ip_address=client_ip(request))
    return _serialize(db, incident, True)


@router.patch("/{incident_id}/checklist/{checklist_id}", dependencies=[Depends(verify_csrf)])
def update_checklist(incident_id: int, checklist_id: int, payload: ChecklistUpdate, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    item = db.query(IncidentChecklist).filter(IncidentChecklist.id == checklist_id, IncidentChecklist.incident_id == incident.id, IncidentChecklist.owner_user_id == user.id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Checklist item tidak ditemukan.")
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident yang sudah ditutup tidak dapat diubah.")
    if item.stage != incident.current_stage:
        raise HTTPException(status_code=409, detail="Checklist hanya dapat diubah pada tahap aktif.")
    if payload.is_checked and len(payload.analyst_claim.strip()) < 12:
        raise HTTPException(status_code=400, detail="Catat konteks/hasil yang diamati; checklist bukan bukti tindakan teknis.")
    item.is_checked = payload.is_checked
    item.analyst_claim = payload.analyst_claim.strip() if payload.is_checked else ""
    item.checked_at = datetime.now(timezone.utc) if payload.is_checked else None
    item.checked_by_user_id = user.id if payload.is_checked else None
    _timeline(db, incident, item.stage, "observation", f"Checklist updated: {item.label}", f"Analyst claim: {item.analyst_claim}" if item.is_checked else "Checklist item unchecked.")
    db.commit()
    return {"id": item.id, "stage": item.stage, "is_checked": item.is_checked, "analyst_claim": item.analyst_claim, "checked_at": item.checked_at.isoformat() if item.checked_at else None}


@router.post("/{incident_id}/notes", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def add_note(incident_id: int, payload: NoteCreate, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident yang sudah ditutup tidak dapat menerima catatan.")
    note = IncidentNote(incident_id=incident.id, owner_user_id=user.id, stage=payload.stage or incident.current_stage, note_kind=payload.note_kind, body=payload.body.strip())
    db.add(note)
    _timeline(db, incident, note.stage or incident.current_stage, "observation", "Analyst note added", f"{payload.note_kind} note recorded.")
    db.commit()
    db.refresh(note)
    return _serialize_note(note)


@router.post("/{incident_id}/timeline", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def add_timeline_event(incident_id: int, payload: TimelineCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident yang sudah ditutup tidak dapat menerima event.")
    event = _timeline(db, incident, payload.stage, payload.event_type, payload.title.strip(), payload.description.strip(), payload.occurred_at)
    db.commit()
    db.refresh(event)
    return _serialize_timeline(event)


@router.post("/{incident_id}/evidence", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def add_evidence(incident_id: int, payload: EvidenceCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident yang sudah ditutup tidak dapat menerima evidence.")
    evidence_payload: dict
    lab_evidence_id = None
    if payload.source_type == "triage_event":
        triage = db.query(SecurityTriage).filter(SecurityTriage.id == incident.source_triage_id, SecurityTriage.user_id == user.id).first()
        events = _json(triage.evidence_events_json) if triage else []
        event = next((item for item in events if item.get("event_id") == payload.source_reference), None)
        if event is None:
            raise HTTPException(status_code=404, detail="Event tidak ditemukan pada triase sumber milik Anda.")
        evidence_payload = {"provenance": "Saved SOC triage snapshot", "triage_id": triage.id, "event": event}
    else:
        try:
            lab_evidence_id = int(payload.source_reference)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Referensi lab evidence harus berupa ID.") from exc
        lab_evidence = db.query(LabEvidence).filter(LabEvidence.id == lab_evidence_id, LabEvidence.user_id == user.id).first()
        if lab_evidence is None:
            raise HTTPException(status_code=404, detail="Lab evidence tidak ditemukan untuk pengguna ini.")
        evidence_payload = {"provenance": "Owned lab evidence", "id": lab_evidence.id, "filename": lab_evidence.original_filename, "mime_type": lab_evidence.mime_type, "size_bytes": lab_evidence.size_bytes, "sha256_checksum": lab_evidence.sha256_checksum, "caption": lab_evidence.caption}
    record = IncidentEvidence(incident_id=incident.id, owner_user_id=user.id, stage=payload.stage, source_type=payload.source_type, source_reference=payload.source_reference, lab_evidence_id=lab_evidence_id, title=payload.title.strip(), evidence_json=json.dumps(evidence_payload, ensure_ascii=False))
    db.add(record)
    _timeline(db, incident, payload.stage, "observation", "Evidence linked", payload.title.strip())
    db.commit()
    db.refresh(record)
    return _serialize_evidence(record)


@router.post("/{incident_id}/transition", dependencies=[Depends(verify_csrf)])
def transition_stage(incident_id: int, payload: TransitionRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident sudah ditutup.")
    current_index = INCIDENT_STAGES.index(incident.current_stage)
    target_index = INCIDENT_STAGES.index(payload.target_stage)
    if target_index <= current_index:
        raise HTTPException(status_code=400, detail="Transisi mundur atau ke tahap yang sama tidak valid.")
    if target_index > current_index + 1 and len(payload.skip_reason.strip()) < 20:
        raise HTTPException(status_code=400, detail="Alasan minimal 20 karakter wajib untuk melewati tahap.")
    required = db.query(IncidentChecklist).filter(IncidentChecklist.incident_id == incident.id, IncidentChecklist.owner_user_id == user.id, IncidentChecklist.stage == incident.current_stage, IncidentChecklist.required.is_(True), IncidentChecklist.is_checked.is_(False)).all()
    if required and len(payload.exception_reason.strip()) < 20:
        raise HTTPException(status_code=400, detail="Checklist wajib belum lengkap; lengkapi atau berikan alasan pengecualian minimal 20 karakter.")
    previous = incident.current_stage
    for index in range(current_index, target_index):
        next_stage = INCIDENT_STAGES[index + 1]
        skipped = index < target_index - 1
        db.add(IncidentStatusHistory(incident_id=incident.id, owner_user_id=user.id, from_stage=INCIDENT_STAGES[index], to_stage=next_stage, transition_type="skip" if skipped else "advance", completion_statement=payload.completion_statement.strip() if not skipped else "Stage dilewati berdasarkan alasan yang dicatat.", execution_type=payload.execution_type if not skipped else "not_applicable", skip_reason=payload.skip_reason.strip() if skipped else "", exception_reason=payload.exception_reason.strip() if index == current_index else ""))
        _timeline(db, incident, INCIDENT_STAGES[index], "decision", f"Stage {'skipped' if skipped else 'advanced'}: {STAGES[next_stage]['label']}", payload.skip_reason.strip() if skipped else payload.completion_statement.strip())
    incident.current_stage = payload.target_stage
    incident.status = "active"
    incident.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(incident)
    log_audit(db, "incident.stage_transition", user.id, "incident", str(incident.id), {"from": previous, "to": payload.target_stage}, client_ip(request))
    return _serialize(db, incident, True)


@router.post("/{incident_id}/close", dependencies=[Depends(verify_csrf)])
def close_incident(incident_id: int, payload: CloseRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.status == "closed":
        raise HTTPException(status_code=409, detail="Incident sudah ditutup.")
    if incident.current_stage != "lessons_learned":
        raise HTTPException(status_code=400, detail="Incident hanya dapat ditutup setelah mencapai Lessons Learned.")
    required = db.query(IncidentChecklist).filter(IncidentChecklist.incident_id == incident.id, IncidentChecklist.owner_user_id == user.id, IncidentChecklist.stage == "lessons_learned", IncidentChecklist.required.is_(True), IncidentChecklist.is_checked.is_(False)).all()
    if required and len(payload.exception_reason.strip()) < 20:
        raise HTTPException(status_code=400, detail="Checklist Lessons Learned belum lengkap dan memerlukan alasan pengecualian.")
    db.add(IncidentStatusHistory(incident_id=incident.id, owner_user_id=user.id, from_stage="lessons_learned", to_stage="closed", transition_type="close", completion_statement=payload.completion_statement.strip(), execution_type=payload.execution_type, exception_reason=payload.exception_reason.strip()))
    incident.status = "closed"
    incident.updated_at = datetime.now(timezone.utc)
    _timeline(db, incident, "lessons_learned", "decision", "Incident closed", payload.completion_statement.strip())
    db.commit()
    db.refresh(incident)
    log_audit(db, "incident.closed", user.id, "incident", str(incident.id), ip_address=client_ip(request))
    return _serialize(db, incident, True)


@router.put("/{incident_id}/assessment", dependencies=[Depends(verify_csrf)])
def save_assessment(incident_id: int, payload: AssessmentRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    if incident.current_stage != "lessons_learned" and incident.status != "closed":
        raise HTTPException(status_code=400, detail="Assessment rubric tersedia setelah tahap Lessons Learned.")
    for item in payload.items:
        record = db.query(IncidentAssessment).filter(IncidentAssessment.incident_id == incident.id, IncidentAssessment.owner_user_id == user.id, IncidentAssessment.criterion_code == item.criterion_code).first()
        if record is None:
            record = IncidentAssessment(incident_id=incident.id, owner_user_id=user.id, criterion_code=item.criterion_code, criterion_label=RUBRIC[item.criterion_code], score=item.score, feedback=item.feedback.strip())
            db.add(record)
        else:
            record.score = item.score
            record.feedback = item.feedback.strip()
    db.commit()
    return {"items": [_serialize_assessment(item) for item in db.query(IncidentAssessment).filter(IncidentAssessment.incident_id == incident.id, IncidentAssessment.owner_user_id == user.id).order_by(IncidentAssessment.criterion_code).all()], "score_percent": round(sum(item.score for item in payload.items) / (len(RUBRIC) * 4) * 100)}


def _build_report(db: Session, incident: Incident, user: User) -> dict:
    detail = _serialize(db, incident, True)
    assessments = detail["assessment"]
    score = round(sum(item["score"] for item in assessments) / (len(RUBRIC) * 4) * 100) if len(assessments) == len(RUBRIC) else None
    return {
        "incident_id": incident.id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {"title": incident.title, "description": incident.description, "status": incident.status, "current_stage": incident.current_stage},
        "severity": incident.severity,
        "priority": incident.priority,
        "source_alert": detail["source_alert"],
        "source_triage_id": incident.source_triage_id,
        "timeline": detail["timeline"],
        "evidence": detail["evidence"],
        "investigation_findings": incident.investigation_findings,
        "analyst_notes": detail["notes"],
        "response_actions": [{"from": h["from_stage"], "to": h["to_stage"], "type": h["execution_type"], "statement": h["completion_statement"], "skip_reason": h["skip_reason"], "exception_reason": h["exception_reason"], "recorded_at": h["created_at"]} for h in detail["status_history"]],
        "recovery_result": [h for h in detail["status_history"] if h["from_stage"] == "recovery" or h["to_stage"] == "lessons_learned"],
        "lessons_learned": [n for n in detail["notes"] if n["stage"] == "lessons_learned"],
        "assessment": {"score_percent": score, "items": assessments},
        "references": detail["source_alert"].get("mitre_candidates", []),
        "interpretation_note": "Actions are analyst statements labeled performed, simulated, recommended, or not applicable; NEXUS does not independently verify operational execution.",
    }


@router.post("/{incident_id}/report", dependencies=[Depends(verify_csrf)])
def generate_report(incident_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    existing_version = db.query(IncidentReport).filter(IncidentReport.incident_id == incident.id, IncidentReport.owner_user_id == user.id).count()
    report = _build_report(db, incident, user)
    record = IncidentReport(incident_id=incident.id, owner_user_id=user.id, report_version=existing_version + 1, report_json=json.dumps(report, ensure_ascii=False))
    db.add(record)
    db.commit()
    db.refresh(record)
    log_audit(db, "incident.report_generated", user.id, "incident_report", str(record.id), {"incident_id": incident.id, "version": record.report_version}, client_ip(request))
    return {"id": record.id, "version": record.report_version, "created_at": record.created_at.isoformat(), "report": report}


@router.get("/{incident_id}/report")
def get_report(incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    incident = _owned_incident(db, user, incident_id)
    report = db.query(IncidentReport).filter(IncidentReport.incident_id == incident.id, IncidentReport.owner_user_id == user.id).order_by(IncidentReport.report_version.desc()).first()
    if report is None:
        raise HTTPException(status_code=404, detail="Belum ada report tersimpan.")
    return {"id": report.id, "version": report.report_version, "created_at": report.created_at.isoformat(), "report": _json(report.report_json)}


@router.get("/{incident_id}/report/export")
def export_report(incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    report_response = get_report(incident_id, db, user)
    content = json.dumps(report_response["report"], ensure_ascii=False, indent=2)
    return Response(content=content, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="nexus-incident-{incident_id}-report.json"', "X-Content-Type-Options": "nosniff"})
