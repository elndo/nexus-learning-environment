"""Personal learning state: progress tracking, notes, and bookmarks (strictly user-scoped)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_csrf
from app.db.models import Bookmark, Lesson, Note, ProgressRecord, Skill, SkillAssessment, User
from app.db.session import get_db

router = APIRouter(prefix="/api/learning", tags=["learning"])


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

    # Record lightweight skill evidence on lesson completion (avoid duplicate per lesson)
    if payload.status == "completed":
        skill = db.query(Skill).filter(Skill.domain == lesson.domain).first()
        if skill:
            exists = (
                db.query(SkillAssessment)
                .filter(
                    SkillAssessment.user_id == user.id,
                    SkillAssessment.skill_id == skill.id,
                    SkillAssessment.source_type == "lesson",
                    SkillAssessment.source_id == lesson.slug,
                )
                .first()
            )
            if not exists:
                db.add(
                    SkillAssessment(
                        skill_id=skill.id,
                        user_id=user.id,
                        source_type="lesson",
                        source_id=lesson.slug,
                        score_percent=80,
                        evidence_note=f"Completed lesson: {lesson.title}",
                    )
                )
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
