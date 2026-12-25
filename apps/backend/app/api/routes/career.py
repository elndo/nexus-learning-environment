"""Career simulation API endpoints for NEXUS (NOC, Network Engineer, IT Infrastructure, SOC)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, get_optional_user, log_audit, verify_csrf
from app.db.models import (
    CareerAttemptEvidence,
    CareerTicket,
    Incident,
    LabEvidence,
    ScenarioAttempt,
    SecurityTriage,
    Skill,
    SkillAssessment,
    User,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/career", tags=["career"])

EVALUATION_LIMITATION_NOTE = (
    "Evaluasi otomatis berbasis kata kunci, kelengkapan checklist, dan panjang laporan bersifat "
    "formatif (heuristik). Skor ini tidak memverifikasi tindakan teknis nyata di perangkat dan "
    "tidak setara dengan kompetensi operasional terverifikasi."
)

ROLE_SKILL_SLUG_MAP = {
    "NOC": "ipv4-subnetting",
    "Network Engineer": "vlan-switching",
    "IT Infrastructure": "linux-ops",
    "System Administrator": "linux-ops",
    "SOC": "soc-triage",
    "SOC Analyst": "blue-team-analysis",
}


class TicketSummaryResponse(BaseModel):
    id: int
    ticket_code: str
    role_track: str
    title: str
    priority: str
    sla_minutes: int
    summary: str
    context: str
    attempt_status: Optional[str] = None
    attempt_score: Optional[int] = None
    submitted_at: Optional[str] = None


class TicketDetailResponse(BaseModel):
    id: int
    ticket_code: str
    role_track: str
    title: str
    priority: str
    sla_minutes: int
    summary: str
    context: str
    sample_log: str
    tasks: List[str]
    rubric: List[str]
    keywords: List[str]
    evaluation_mode: str = "automated_heuristic"
    limitation_note: str = EVALUATION_LIMITATION_NOTE
    attempt: Optional[Dict[str, Any]] = None


class DraftAttemptRequest(BaseModel):
    report_markdown: str = Field(default="", max_length=20000)
    checklist: Dict[str, bool] = Field(default_factory=dict)


class SubmitAttemptRequest(BaseModel):
    report_markdown: str = Field(..., min_length=20, max_length=20000)
    checklist: Dict[str, bool] = Field(default_factory=dict)


class EvidenceLinkRequest(BaseModel):
    source_type: str = Field(pattern=r"^(security_triage|incident|lab_evidence)$")
    source_id: str = Field(min_length=1, max_length=64)


class AttemptResponse(BaseModel):
    id: int
    ticket_code: str
    role_track: str
    status: str
    report_markdown: str
    checklist: Dict[str, bool]
    rubric_scores: Dict[str, int]
    total_score: Optional[int]
    feedback: str
    evaluation_mode: str = "automated_heuristic"
    limitation_note: str = EVALUATION_LIMITATION_NOTE
    started_at: str
    submitted_at: Optional[str]


class CareerHistoryRow(BaseModel):
    attempt_id: int
    ticket_code: str
    title: str
    role_track: str
    priority: str
    status: str
    total_score: Optional[int]
    started_at: str
    submitted_at: Optional[str]


def parse_json_list(raw: str) -> List[str]:
    try:
        val = json.loads(raw)
        if isinstance(val, list):
            return [str(x) for x in val]
    except Exception:
        pass
    return []


def parse_json_dict(raw: str) -> Dict[str, Any]:
    try:
        val = json.loads(raw)
        if isinstance(val, dict):
            return val
    except Exception:
        pass
    return {}


def _serialize_attempt_dict(db: Session, att: ScenarioAttempt) -> Dict[str, Any]:
    links = (
        db.query(CareerAttemptEvidence)
        .filter(CareerAttemptEvidence.attempt_id == att.id)
        .order_by(CareerAttemptEvidence.id)
        .all()
    )
    return {
        "id": att.id,
        "status": att.status,
        "report_markdown": att.report_markdown,
        "checklist": parse_json_dict(att.checklist_json),
        "rubric_scores": parse_json_dict(att.rubric_scores_json),
        "total_score": att.total_score,
        "feedback": att.feedback,
        "evidence_links": [
            {
                "id": lnk.id,
                "source_type": lnk.source_type,
                "source_id": lnk.source_id,
                "label": lnk.label,
                "linked_at": lnk.linked_at.isoformat() if lnk.linked_at else None,
            }
            for lnk in links
        ],
        "started_at": att.started_at.isoformat() if att.started_at else None,
        "submitted_at": att.submitted_at.isoformat() if att.submitted_at else None,
    }


def _score_heuristic_rubric(
    report_markdown: str,
    checklist: Dict[str, bool],
    tasks_list: List[str],
    rubric_list: List[str],
    keywords_list: List[str],
) -> tuple[int, Dict[str, int], str]:
    text_lower = report_markdown.lower()
    valid_tasks = set(tasks_list)
    checklist_done_count = sum(1 for k, v in checklist.items() if v and (not valid_tasks or k in valid_tasks))
    total_tasks = max(1, len(tasks_list))

    matched_keywords = [k for k in keywords_list if k.lower() in text_lower]
    keyword_pct = round((len(matched_keywords) / max(1, len(keywords_list))) * 100) if keywords_list else 75
    checklist_pct = round((checklist_done_count / total_tasks) * 100)
    report_len = len(report_markdown.strip())
    completeness_pct = 100 if report_len >= 200 else round((report_len / 200) * 100)

    # Weighted heuristic: 40% technical terms, 30% checklist, 30% report detail
    total_score = min(100, round(keyword_pct * 0.4 + checklist_pct * 0.3 + completeness_pct * 0.3))

    # Map each rubric criterion transparently to the closest heuristic dimension
    rubric_scores: Dict[str, int] = {}
    for idx, rub in enumerate(rubric_list):
        if idx == 0:
            rubric_scores[rub] = keyword_pct
        elif idx == 1:
            rubric_scores[rub] = checklist_pct
        else:
            rubric_scores[rub] = completeness_pct

    feedback = (
        f"Skor heuristik: {total_score}/100. "
        f"Istilah teknis: {len(matched_keywords)}/{len(keywords_list)} ({keyword_pct}%). "
        f"Checklist investigasi: {checklist_done_count}/{total_tasks} ({checklist_pct}%). "
        f"Kelengkapan laporan: {report_len} karakter ({completeness_pct}%). "
        f"Catatan: {EVALUATION_LIMITATION_NOTE}"
    )
    return total_score, rubric_scores, feedback


@router.get("/tickets", response_model=List[TicketSummaryResponse])
def list_tickets(
    role_track: Optional[str] = Query(default=None, max_length=64),
    priority: Optional[str] = Query(default=None, max_length=32),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """List published career simulation tickets with user's attempt status if logged in."""
    query = db.query(CareerTicket).filter(CareerTicket.status == "published")
    if role_track:
        query = query.filter(CareerTicket.role_track == role_track)
    if priority:
        query = query.filter(CareerTicket.priority == priority)

    tickets = query.order_by(CareerTicket.ticket_code).all()
    user_attempts: Dict[int, ScenarioAttempt] = {}
    if current_user:
        attempts = db.query(ScenarioAttempt).filter(ScenarioAttempt.user_id == current_user.id).all()
        user_attempts = {a.ticket_id: a for a in attempts}

    return [
        TicketSummaryResponse(
            id=t.id,
            ticket_code=t.ticket_code,
            role_track=t.role_track,
            title=t.title,
            priority=t.priority,
            sla_minutes=t.sla_minutes,
            summary=t.summary,
            context=t.context,
            attempt_status=user_attempts[t.id].status if t.id in user_attempts else None,
            attempt_score=user_attempts[t.id].total_score if t.id in user_attempts else None,
            submitted_at=(
                user_attempts[t.id].submitted_at.isoformat()
                if t.id in user_attempts and user_attempts[t.id].submitted_at
                else None
            ),
        )
        for t in tickets
    ]


@router.get("/history", response_model=List[CareerHistoryRow])
def list_career_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return authenticated learner's career simulation attempt history."""
    rows = (
        db.query(ScenarioAttempt, CareerTicket)
        .join(CareerTicket, CareerTicket.id == ScenarioAttempt.ticket_id)
        .filter(ScenarioAttempt.user_id == current_user.id)
        .order_by(ScenarioAttempt.updated_at.desc())
        .all()
    )
    return [
        CareerHistoryRow(
            attempt_id=att.id,
            ticket_code=t.ticket_code,
            title=t.title,
            role_track=t.role_track,
            priority=t.priority,
            status=att.status,
            total_score=att.total_score,
            started_at=att.started_at.isoformat() if att.started_at else "",
            submitted_at=att.submitted_at.isoformat() if att.submitted_at else None,
        )
        for att, t in rows
    ]


@router.get("/tickets/{ticket_code}", response_model=TicketDetailResponse)
def get_ticket_detail(
    ticket_code: str,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Get ticket detail and current user's attempt status (strictly user-scoped)."""
    ticket = (
        db.query(CareerTicket)
        .filter(CareerTicket.ticket_code == ticket_code, CareerTicket.status == "published")
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket tidak ditemukan.")

    att_dict = None
    if current_user:
        att = (
            db.query(ScenarioAttempt)
            .filter(ScenarioAttempt.ticket_id == ticket.id, ScenarioAttempt.user_id == current_user.id)
            .first()
        )
        if att:
            att_dict = _serialize_attempt_dict(db, att)

    return TicketDetailResponse(
        id=ticket.id,
        ticket_code=ticket.ticket_code,
        role_track=ticket.role_track,
        title=ticket.title,
        priority=ticket.priority,
        sla_minutes=ticket.sla_minutes,
        summary=ticket.summary,
        context=ticket.context,
        sample_log=ticket.sample_log,
        tasks=parse_json_list(ticket.tasks_json),
        rubric=parse_json_list(ticket.rubric_json),
        keywords=parse_json_list(ticket.keywords_json),
        attempt=att_dict,
    )


@router.post(
    "/tickets/{ticket_code}/attempt",
    response_model=AttemptResponse,
    dependencies=[Depends(verify_csrf)],
)
def save_draft_attempt(
    ticket_code: str,
    req: DraftAttemptRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Save or update draft ticket attempt (user-scoped, CSRF-protected)."""
    ticket = (
        db.query(CareerTicket)
        .filter(CareerTicket.ticket_code == ticket_code, CareerTicket.status == "published")
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket tidak ditemukan.")

    att = (
        db.query(ScenarioAttempt)
        .filter(ScenarioAttempt.ticket_id == ticket.id, ScenarioAttempt.user_id == current_user.id)
        .first()
    )
    now = datetime.now(timezone.utc)
    if not att:
        att = ScenarioAttempt(
            ticket_id=ticket.id,
            user_id=current_user.id,
            status="in_progress",
            report_markdown=req.report_markdown,
            checklist_json=json.dumps(req.checklist),
            started_at=now,
        )
        db.add(att)
    else:
        if att.status == "resolved":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tiket sudah diselesaikan dan tidak dapat diubah sebagai draft.",
            )
        att.status = "in_progress"
        att.report_markdown = req.report_markdown
        att.checklist_json = json.dumps(req.checklist)
        att.updated_at = now

    db.commit()
    db.refresh(att)
    log_audit(
        db,
        action="career.draft_saved",
        actor_user_id=current_user.id,
        resource_type="career_ticket",
        resource_id=ticket.ticket_code,
        ip_address=client_ip(request),
    )

    return AttemptResponse(
        id=att.id,
        ticket_code=ticket.ticket_code,
        role_track=ticket.role_track,
        status=att.status,
        report_markdown=att.report_markdown,
        checklist=parse_json_dict(att.checklist_json),
        rubric_scores=parse_json_dict(att.rubric_scores_json),
        total_score=att.total_score,
        feedback=att.feedback,
        started_at=att.started_at.isoformat() if att.started_at else "",
        submitted_at=att.submitted_at.isoformat() if att.submitted_at else None,
    )


@router.get("/evidence-options")
def list_user_evidence_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, List[Dict[str, Any]]]:
    """List only the current user's owned triages, incidents, and lab evidence for linking."""
    triages = (
        db.query(SecurityTriage)
        .filter(SecurityTriage.user_id == current_user.id)
        .order_by(SecurityTriage.id.desc())
        .limit(20)
        .all()
    )
    incidents = (
        db.query(Incident)
        .filter(Incident.user_id == current_user.id)
        .order_by(Incident.id.desc())
        .limit(20)
        .all()
    )
    lab_ev = (
        db.query(LabEvidence)
        .filter(LabEvidence.user_id == current_user.id)
        .order_by(LabEvidence.id.desc())
        .limit(20)
        .all()
    )
    return {
        "security_triages": [
            {"source_id": str(t.id), "label": f"Triage #{t.id}: {t.dataset_code} ({t.severity})"} for t in triages
        ],
        "incidents": [
            {"source_id": str(i.id), "label": f"Incident {i.incident_code}: {i.title} ({i.current_stage})"}
            for i in incidents
        ],
        "lab_evidence": [
            {"source_id": str(e.id), "label": f"Evidence #{e.id}: {e.original_filename}"} for e in lab_ev
        ],
    }


@router.post(
    "/tickets/{ticket_code}/evidence-link",
    dependencies=[Depends(verify_csrf)],
)
def link_evidence_to_ticket(
    ticket_code: str,
    req: EvidenceLinkRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Attach user-owned triage, incident, or lab evidence to a career ticket attempt."""
    ticket = (
        db.query(CareerTicket)
        .filter(CareerTicket.ticket_code == ticket_code, CareerTicket.status == "published")
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket tidak ditemukan.")

    try:
        numeric_id = int(req.source_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID evidence tidak valid.") from exc

    label = ""
    if req.source_type == "security_triage":
        rec = (
            db.query(SecurityTriage)
            .filter(SecurityTriage.id == numeric_id, SecurityTriage.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SOC triage tidak ditemukan atau bukan milik Anda.")
        label = f"Triage #{rec.id}: {rec.dataset_code} ({rec.severity})"
    elif req.source_type == "incident":
        rec = (
            db.query(Incident)
            .filter(Incident.id == numeric_id, Incident.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident tidak ditemukan atau bukan milik Anda.")
        label = f"Incident {rec.incident_code}: {rec.title} ({rec.current_stage})"
    else:
        rec = (
            db.query(LabEvidence)
            .filter(LabEvidence.id == numeric_id, LabEvidence.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lab evidence tidak ditemukan atau bukan milik Anda.")
        label = f"Evidence #{rec.id}: {rec.original_filename}"

    now = datetime.now(timezone.utc)
    att = (
        db.query(ScenarioAttempt)
        .filter(ScenarioAttempt.ticket_id == ticket.id, ScenarioAttempt.user_id == current_user.id)
        .first()
    )
    if not att:
        att = ScenarioAttempt(
            ticket_id=ticket.id,
            user_id=current_user.id,
            status="in_progress",
            report_markdown="",
            checklist_json="{}",
            started_at=now,
        )
        db.add(att)
        db.commit()
        db.refresh(att)

    existing = (
        db.query(CareerAttemptEvidence)
        .filter(
            CareerAttemptEvidence.attempt_id == att.id,
            CareerAttemptEvidence.source_type == req.source_type,
            CareerAttemptEvidence.source_id == req.source_id,
        )
        .first()
    )
    if not existing:
        existing = CareerAttemptEvidence(
            attempt_id=att.id,
            user_id=current_user.id,
            source_type=req.source_type,
            source_id=req.source_id,
            label=label[:240],
        )
        db.add(existing)
        db.commit()
        db.refresh(existing)

    log_audit(
        db,
        action="career.evidence_linked",
        actor_user_id=current_user.id,
        resource_type="career_ticket",
        resource_id=ticket.ticket_code,
        metadata={"source_type": req.source_type, "source_id": req.source_id},
        ip_address=client_ip(request),
    )
    return {
        "id": existing.id,
        "source_type": existing.source_type,
        "source_id": existing.source_id,
        "label": existing.label,
    }


@router.post(
    "/tickets/{ticket_code}/submit",
    response_model=AttemptResponse,
    dependencies=[Depends(verify_csrf)],
)
def submit_attempt(
    ticket_code: str,
    req: SubmitAttemptRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit ticket resolution, compute heuristic rubric, and record SkillAssessment."""
    ticket = (
        db.query(CareerTicket)
        .filter(CareerTicket.ticket_code == ticket_code, CareerTicket.status == "published")
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket tidak ditemukan.")

    rubric_list = parse_json_list(ticket.rubric_json)
    keywords_list = parse_json_list(ticket.keywords_json)
    tasks_list = parse_json_list(ticket.tasks_json)

    total_score, rubric_scores, feedback_text = _score_heuristic_rubric(
        req.report_markdown,
        req.checklist,
        tasks_list,
        rubric_list,
        keywords_list,
    )

    att = (
        db.query(ScenarioAttempt)
        .filter(ScenarioAttempt.ticket_id == ticket.id, ScenarioAttempt.user_id == current_user.id)
        .first()
    )
    now = datetime.now(timezone.utc)
    if not att:
        att = ScenarioAttempt(
            ticket_id=ticket.id,
            user_id=current_user.id,
            status="resolved",
            report_markdown=req.report_markdown,
            checklist_json=json.dumps(req.checklist),
            rubric_scores_json=json.dumps(rubric_scores),
            total_score=total_score,
            feedback=feedback_text,
            started_at=now,
            submitted_at=now,
        )
        db.add(att)
    else:
        att.status = "resolved"
        att.report_markdown = req.report_markdown
        att.checklist_json = json.dumps(req.checklist)
        att.rubric_scores_json = json.dumps(rubric_scores)
        att.total_score = total_score
        att.feedback = feedback_text
        att.submitted_at = now

    target_skill_slug = ROLE_SKILL_SLUG_MAP.get(ticket.role_track, "ipv4-subnetting")
    skill = db.query(Skill).filter(Skill.slug == target_skill_slug).first()
    if skill:
        existing_sa = (
            db.query(SkillAssessment)
            .filter(
                SkillAssessment.user_id == current_user.id,
                SkillAssessment.skill_id == skill.id,
                SkillAssessment.source_type == "career_ticket",
                SkillAssessment.source_id == ticket.ticket_code,
            )
            .first()
        )
        note = (
            f"Simulasi {ticket.ticket_code} ({ticket.title}) — skor heuristik {total_score}% "
            "(evaluasi formatif, belum diverifikasi pada perangkat nyata)."
        )
        if existing_sa:
            existing_sa.score_percent = total_score
            existing_sa.evidence_note = note
            existing_sa.assessed_at = now
        else:
            db.add(
                SkillAssessment(
                    skill_id=skill.id,
                    user_id=current_user.id,
                    source_type="career_ticket",
                    source_id=ticket.ticket_code,
                    score_percent=total_score,
                    evidence_note=note,
                    assessed_at=now,
                )
            )

    db.commit()
    db.refresh(att)
    log_audit(
        db,
        action="career.ticket_submitted",
        actor_user_id=current_user.id,
        resource_type="career_ticket",
        resource_id=ticket.ticket_code,
        metadata={"total_score": total_score, "evaluation_mode": "automated_heuristic"},
        ip_address=client_ip(request),
    )

    return AttemptResponse(
        id=att.id,
        ticket_code=ticket.ticket_code,
        role_track=ticket.role_track,
        status=att.status,
        report_markdown=att.report_markdown,
        checklist=parse_json_dict(att.checklist_json),
        rubric_scores=parse_json_dict(att.rubric_scores_json),
        total_score=att.total_score,
        feedback=att.feedback,
        started_at=att.started_at.isoformat() if att.started_at else "",
        submitted_at=att.submitted_at.isoformat() if att.submitted_at else None,
    )


@router.get("/evidence-options")
def list_user_evidence_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, List[Dict[str, Any]]]:
    """List only the current user's owned triages, incidents, and lab evidence for linking."""
    triages = (
        db.query(SecurityTriage)
        .filter(SecurityTriage.user_id == current_user.id)
        .order_by(SecurityTriage.id.desc())
        .limit(20)
        .all()
    )
    incidents = (
        db.query(Incident)
        .filter(Incident.user_id == current_user.id)
        .order_by(Incident.id.desc())
        .limit(20)
        .all()
    )
    lab_ev = (
        db.query(LabEvidence)
        .filter(LabEvidence.user_id == current_user.id)
        .order_by(LabEvidence.id.desc())
        .limit(20)
        .all()
    )
    return {
        "security_triages": [
            {"source_id": str(t.id), "label": f"Triage #{t.id}: {t.dataset_code} ({t.severity})"} for t in triages
        ],
        "incidents": [
            {"source_id": str(i.id), "label": f"Incident {i.incident_code}: {i.title} ({i.current_stage})"}
            for i in incidents
        ],
        "lab_evidence": [
            {"source_id": str(e.id), "label": f"Evidence #{e.id}: {e.original_filename}"} for e in lab_ev
        ],
    }


@router.post(
    "/tickets/{ticket_code}/evidence-link",
    dependencies=[Depends(verify_csrf)],
)
def link_evidence_to_ticket(
    ticket_code: str,
    req: EvidenceLinkRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Attach user-owned triage, incident, or lab evidence to a career ticket attempt."""
    ticket = (
        db.query(CareerTicket)
        .filter(CareerTicket.ticket_code == ticket_code, CareerTicket.status == "published")
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket tidak ditemukan.")

    try:
        numeric_id = int(req.source_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID evidence tidak valid.") from exc

    label = ""
    if req.source_type == "security_triage":
        rec = (
            db.query(SecurityTriage)
            .filter(SecurityTriage.id == numeric_id, SecurityTriage.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SOC triage tidak ditemukan atau bukan milik Anda.")
        label = f"Triage #{rec.id}: {rec.dataset_code} ({rec.severity})"
    elif req.source_type == "incident":
        rec = (
            db.query(Incident)
            .filter(Incident.id == numeric_id, Incident.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident tidak ditemukan atau bukan milik Anda.")
        label = f"Incident {rec.incident_code}: {rec.title} ({rec.current_stage})"
    else:
        rec = (
            db.query(LabEvidence)
            .filter(LabEvidence.id == numeric_id, LabEvidence.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lab evidence tidak ditemukan atau bukan milik Anda.")
        label = f"Evidence #{rec.id}: {rec.original_filename}"

    now = datetime.now(timezone.utc)
    att = (
        db.query(ScenarioAttempt)
        .filter(ScenarioAttempt.ticket_id == ticket.id, ScenarioAttempt.user_id == current_user.id)
        .first()
    )
    if not att:
        att = ScenarioAttempt(
            ticket_id=ticket.id,
            user_id=current_user.id,
            status="in_progress",
            report_markdown="",
            checklist_json="{}",
            started_at=now,
        )
        db.add(att)
        db.commit()
        db.refresh(att)

    existing = (
        db.query(CareerAttemptEvidence)
        .filter(
            CareerAttemptEvidence.attempt_id == att.id,
            CareerAttemptEvidence.source_type == req.source_type,
            CareerAttemptEvidence.source_id == req.source_id,
        )
        .first()
    )
    if not existing:
        existing = CareerAttemptEvidence(
            attempt_id=att.id,
            user_id=current_user.id,
            source_type=req.source_type,
            source_id=req.source_id,
            label=label[:240],
        )
        db.add(existing)
        db.commit()
        db.refresh(existing)

    log_audit(
        db,
        action="career.evidence_linked",
        actor_user_id=current_user.id,
        resource_type="career_ticket",
        resource_id=ticket.ticket_code,
        metadata={"source_type": req.source_type, "source_id": req.source_id},
        ip_address=client_ip(request),
    )
    return {
        "id": existing.id,
        "source_type": existing.source_type,
        "source_id": existing.source_id,
        "label": existing.label,
    }
