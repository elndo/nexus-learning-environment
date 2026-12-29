"""Personal learning state: progress tracking, notes, and bookmarks (strictly user-scoped)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.db.models import (
    Bookmark,
    CareerTicket,
    Lab,
    Lesson,
    Note,
    ProgressRecord,
    ScenarioAttempt,
    Skill,
    SkillAssessment,
    User,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/learning", tags=["learning"])


def _recommendations_for_skill(db: Session, skill: Skill) -> dict:
    """Suggest relevant lessons, labs, and career tickets from DB for closing skill gaps."""
    domain_candidates = {skill.domain}
    if skill.domain in {"Blue Team", "Network Security", "Web Application Security", "Vulnerability Management"}:
        domain_candidates.add("Cybersecurity")
    if skill.domain == "Linux & Infrastructure":
        domain_candidates.add("IT Infrastructure")

    lessons = (
        db.query(Lesson.slug, Lesson.title)
        .filter(Lesson.archived_at.is_(None), Lesson.domain.in_(domain_candidates))
        .order_by(Lesson.id)
        .limit(2)
        .all()
    )
    labs = (
        db.query(Lab.slug, Lab.lab_code, Lab.title)
        .filter(Lab.domain.in_(domain_candidates))
        .order_by(Lab.id)
        .limit(2)
        .all()
    )
    tickets = (
        db.query(CareerTicket.ticket_code, CareerTicket.title, CareerTicket.role_track)
        .filter(CareerTicket.status == "published")
        .order_by(CareerTicket.id)
        .all()
    )
    role_lower = skill.target_role.lower()
    matched_tickets = [
        {"ticket_code": t.ticket_code, "title": t.title, "role_track": t.role_track}
        for t in tickets
        if t.role_track.lower() in role_lower or any(tok in t.role_track.lower() for tok in role_lower.split("/"))
    ][:2]

    return {
        "lessons": [{"slug": l.slug, "title": l.title} for l in lessons],
        "labs": [{"slug": lb.slug, "lab_code": lb.lab_code, "title": lb.title} for lb in labs],
        "tickets": matched_tickets,
    }


@router.get("/skills/matrix")
def get_skill_matrix(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    """Skill evidence is based only on scored exams, scored lab rubrics, or submitted career simulations (never lesson opens)."""
    result: list[dict] = []
    for skill in db.query(Skill).order_by(Skill.domain, Skill.name).all():
        assessments = (
            db.query(SkillAssessment)
            .filter(
                SkillAssessment.user_id == user.id,
                SkillAssessment.skill_id == skill.id,
                SkillAssessment.source_type.in_(["exam_objective", "lab_rubric", "career_ticket"]),
            )
            .order_by(SkillAssessment.assessed_at.desc(), SkillAssessment.id.desc())
            .all()
        )
        best = max((assessment.score_percent for assessment in assessments), default=None)
        level = (
            "Not assessed"
            if best is None
            else "Foundational"
            if best < 40
            else "Developing"
            if best < 70
            else "Competent"
            if best < 85
            else "Proficient"
        )
        gap_note = (
            "Belum ada assessment tersimpan. Kerjakan exam objective, lab rubric, atau simulasi tiket terkait."
            if best is None
            else "Skor masih di bawah target 70%. Tinjau kembali materi dan ulangi lab/exam terkait."
            if best < 70
            else "Kompetensi berkembang baik; lanjutkan ke skenario atau lab dengan tingkat kesulitan lebih tinggi."
        )
        result.append(
            {
                "skill_slug": skill.slug,
                "domain": skill.domain,
                "name": skill.name,
                "target_role": skill.target_role,
                "description": skill.description,
                "level": level,
                "best_score": best,
                "latest_score": assessments[0].score_percent if assessments else None,
                "evidence_count": len(assessments),
                "evidence": [
                    {
                        "source_type": a.source_type,
                        "source_id": a.source_id,
                        "score_percent": a.score_percent,
                        "assessed_at": a.assessed_at.isoformat(),
                        "note": a.evidence_note,
                    }
                    for a in assessments[:15]
                ],
                "gap_note": gap_note,
                "recommendations": _recommendations_for_skill(db, skill),
            }
        )
    return result


@router.get("/skills/portfolio")
def export_skill_portfolio(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    """Export authenticated learner's skill matrix and career simulation summary as JSON attachment."""
    import json

    matrix = get_skill_matrix(db=db, user=user)
    career_rows = (
        db.query(ScenarioAttempt, CareerTicket)
        .join(CareerTicket, CareerTicket.id == ScenarioAttempt.ticket_id)
        .filter(ScenarioAttempt.user_id == user.id, ScenarioAttempt.status == "resolved")
        .order_by(ScenarioAttempt.submitted_at.desc())
        .all()
    )
    payload = {
        "schema_version": "1.0",
        "learner": {"username": user.username, "display_name": user.display_name},
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Portofolio bukti belajar lokal NEXUS. Skor simulasi tiket bersifat heuristik formatif.",
        "skills": matrix,
        "resolved_career_tickets": [
            {
                "ticket_code": t.ticket_code,
                "title": t.title,
                "role_track": t.role_track,
                "total_score": att.total_score,
                "submitted_at": att.submitted_at.isoformat() if att.submitted_at else None,
            }
            for att, t in career_rows
        ],
    }
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return Response(
        content=body,
        media_type="application/json; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="nexus-skill-portfolio.json"',
            "X-Content-Type-Options": "nosniff",
        },
    )


class ProgressUpdateRequest(BaseModel):
    status: str = Field(pattern=r"^(in_progress|completed)$")
    percent_complete: int = Field(default=100, ge=0, le=100)


class NoteUpdateRequest(BaseModel):
    content_markdown: str = Field(default="", max_length=20000)


class BookmarkToggleRequest(BaseModel):
    target_type: str = Field(pattern=r"^(lesson|lab|course|ticket)$")
    target_id: str = Field(min_length=1, max_length=140)


@router.get("/progress")
def get_my_progress(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    recs = (
        db.query(ProgressRecord, Lesson.slug)
        .join(Lesson, Lesson.id == ProgressRecord.lesson_id)
        .filter(ProgressRecord.user_id == user.id)
        .all()
    )
    return [
        {
            "lesson_slug": slug,
            "status": rec.status,
            "percent_complete": rec.percent_complete,
            "completed_at": rec.completed_at.isoformat() if rec.completed_at else None,
        }
        for rec, slug in recs
    ]


@router.put("/lessons/{slug}/progress", dependencies=[Depends(verify_csrf)])
def update_lesson_progress(
    slug: str,
    payload: ProgressUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    lesson = db.query(Lesson).filter(Lesson.slug == slug, Lesson.archived_at.is_(None)).first()
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson tidak ditemukan.")
    rec = (
        db.query(ProgressRecord)
        .filter(ProgressRecord.user_id == user.id, ProgressRecord.lesson_id == lesson.id)
        .first()
    )
    now = datetime.now(timezone.utc)
    if rec is None:
        rec = ProgressRecord(
            user_id=user.id,
            lesson_id=lesson.id,
            status=payload.status,
            percent_complete=100 if payload.status == "completed" else payload.percent_complete,
            completed_at=now if payload.status == "completed" else None,
        )
        db.add(rec)
    else:
        rec.status = payload.status
        rec.percent_complete = 100 if payload.status == "completed" else payload.percent_complete
        rec.completed_at = now if payload.status == "completed" else rec.completed_at
    db.commit()

    return {
        "lesson_slug": lesson.slug,
        "status": rec.status,
        "percent_complete": rec.percent_complete,
        "completed_at": rec.completed_at.isoformat() if rec.completed_at else None,
    }


@router.get("/notes/{target_type}/{target_id}")
def get_note(
    target_type: str,
    target_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    note = (
        db.query(Note)
        .filter(Note.user_id == user.id, Note.target_type == target_type, Note.target_id == target_id)
        .first()
    )
    return {
        "target_type": target_type,
        "target_id": target_id,
        "content_markdown": note.content_markdown if note else "",
        "updated_at": note.updated_at.isoformat() if note and note.updated_at else None,
    }


@router.put("/notes/{target_type}/{target_id}", dependencies=[Depends(verify_csrf)])
def upsert_note(
    target_type: str,
    target_id: str,
    payload: NoteUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    if target_type not in {"lesson", "lab", "course", "ticket"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tipe target catatan tidak valid.")
    note = (
        db.query(Note)
        .filter(Note.user_id == user.id, Note.target_type == target_type, Note.target_id == target_id)
        .first()
    )
    if note is None:
        note = Note(
            user_id=user.id,
            target_type=target_type,
            target_id=target_id,
            content_markdown=payload.content_markdown,
        )
        db.add(note)
    else:
        note.content_markdown = payload.content_markdown
    db.commit()
    db.refresh(note)
    return {
        "target_type": target_type,
        "target_id": target_id,
        "content_markdown": note.content_markdown,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }


@router.get("/bookmarks")
def list_bookmarks(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    items = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == user.id)
        .order_by(Bookmark.id.desc())
        .all()
    )
    return [
        {
            "target_type": b.target_type,
            "target_id": b.target_id,
            "created_at": b.created_at.isoformat() if b.created_at else None,
        }
        for b in items
    ]


@router.post("/bookmarks/toggle", dependencies=[Depends(verify_csrf)])
def toggle_bookmark(
    payload: BookmarkToggleRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    existing = (
        db.query(Bookmark)
        .filter(
            Bookmark.user_id == user.id,
            Bookmark.target_type == payload.target_type,
            Bookmark.target_id == payload.target_id,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"bookmarked": False, "target_type": payload.target_type, "target_id": payload.target_id}
    db.add(Bookmark(user_id=user.id, target_type=payload.target_type, target_id=payload.target_id))
    db.commit()
    return {"bookmarked": True, "target_type": payload.target_type, "target_id": payload.target_id}
