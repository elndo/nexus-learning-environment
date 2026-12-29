"""Explicit, versioned, PII-free offline lesson pack endpoints."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import Course, Lesson, Module
from app.db.session import get_db

router = APIRouter(prefix="/api/offline", tags=["offline"])


def _loads(raw: str, fallback):
    try:
        return json.loads(raw) if raw else fallback
    except (ValueError, TypeError):
        return fallback


def _build_pack_lessons(db: Session, course: Course) -> list[dict]:
    modules = db.query(Module).filter(Module.course_id == course.id).order_by(Module.sort_order).all()
    mod_ids = [m.id for m in modules]
    if not mod_ids:
        return []
    lessons = (
        db.query(Lesson)
        .filter(Lesson.module_id.in_(mod_ids), Lesson.archived_at.is_(None))
        .order_by(Lesson.sort_order, Lesson.id)
        .all()
    )
    return [
        {
            "slug": l.slug,
            "course_slug": course.slug,
            "title": l.title,
            "summary": l.summary,
            "domain": l.domain,
            "level": l.level,
            "estimated_minutes": l.estimated_minutes,
            "prerequisites": _loads(l.prerequisites_json, []),
            "objectives": _loads(l.objectives_json, []),
            "sections": _loads(l.sections_json, []),
            "glossary": _loads(l.glossary_json, []),
            "real_world_context": l.real_world_context,
            "diagram_kind": l.diagram_kind,
            "commands": _loads(l.commands_json, []),
            "expected_output": l.expected_output,
            "troubleshooting": _loads(l.troubleshooting_json, []),
            "practice_prompt": l.practice_prompt,
            "knowledge_check": _loads(l.knowledge_check_json, []),
            "references": _loads(l.references_json, []),
            "version": l.version,
            "status": l.status,
        }
        for l in lessons
    ]


@router.get("/packs")
def list_offline_packs(db: Session = Depends(get_db)) -> list[dict]:
    courses = db.query(Course).filter(Course.archived_at.is_(None)).order_by(Course.id).all()
    out: list[dict] = []
    for c in courses:
        lessons = _build_pack_lessons(db, c)
        approx_bytes = len(json.dumps(lessons, ensure_ascii=False).encode("utf-8"))
        out.append(
            {
                "pack_id": c.slug,
                "title": c.title,
                "domain": c.domain,
                "version": c.version,
                "lesson_count": len(lessons),
                "approx_bytes": approx_bytes,
            }
        )
    return out


@router.get("/packs/{pack_id}")
def download_offline_pack(pack_id: str, db: Session = Depends(get_db)) -> dict:
    course = db.query(Course).filter(Course.slug == pack_id, Course.archived_at.is_(None)).first()
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offline pack tidak ditemukan.")
    lessons = _build_pack_lessons(db, course)
    return {
        "schema_version": "1.0",
        "pack_id": course.slug,
        "title": course.title,
        "domain": course.domain,
        "pack_version": course.version,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "contains_user_data": False,
        "lessons": lessons,
    }
