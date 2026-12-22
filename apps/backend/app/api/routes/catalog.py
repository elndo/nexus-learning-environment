"""Core catalog, learning paths, courses, lessons, certifications, and resource library API."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.db.fts import search_fts
from app.db.models import (
    CareerTicket,
    CertificationBlueprint,
    Course,
    Lab,
    LearningPath,
    Lesson,
    Module,
    PathCourse,
    ProgressRecord,
    Question,
    SourceReference,
    User,
)
from app.db.session import get_db

router = APIRouter(prefix="/api", tags=["catalog"])


def _loads(raw: str, fallback):
    try:
        return json.loads(raw) if raw else fallback
    except (ValueError, TypeError):
        return fallback


@router.get("/dashboard/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> dict:
    courses_count = db.query(Course).filter(Course.archived_at.is_(None)).count()
    lessons_count = db.query(Lesson).filter(Lesson.archived_at.is_(None)).count()
    labs_count = db.query(Lab).count()
    tickets_count = db.query(CareerTicket).count()
    questions_count = db.query(Question).filter(Question.archived_at.is_(None)).count()
    completed_lessons = 0
    if user:
        completed_lessons = (
            db.query(ProgressRecord)
            .filter(ProgressRecord.user_id == user.id, ProgressRecord.status == "completed")
            .count()
        )
    return {
        "courses_count": courses_count,
        "lessons_count": lessons_count,
        "labs_count": labs_count,
        "tickets_count": tickets_count,
        "questions_count": questions_count,
        "completed_lessons": completed_lessons,
        "authenticated": user is not None,
    }


@router.get("/search")
def global_search(
    q: str = Query(default="", max_length=120),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    results = search_fts(db, q, limit=limit) if q.strip() else []
    return {"query": q.strip(), "results": results}


@router.get("/paths")
def list_paths(db: Session = Depends(get_db)) -> list[dict]:
    paths = db.query(LearningPath).order_by(LearningPath.id).all()
    out: list[dict] = []
    for p in paths:
        links = (
            db.query(Course.slug)
            .join(PathCourse, PathCourse.course_id == Course.id)
            .filter(PathCourse.path_id == p.id)
            .order_by(PathCourse.sort_order)
            .all()
        )
        out.append(
            {
                "slug": p.slug,
                "title": p.title,
                "career_track": p.career_track,
                "level": p.level,
                "estimated_hours": p.estimated_hours,
                "summary": p.description,
                "outcome": p.outcome,
                "course_slugs": [row[0] for row in links],
                "status": p.status,
            }
        )
    return out


@router.get("/paths/{slug}")
def get_path(slug: str, db: Session = Depends(get_db)) -> dict:
    p = db.query(LearningPath).filter(LearningPath.slug == slug).first()
    if p is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning path tidak ditemukan.")
    courses = (
        db.query(Course)
        .join(PathCourse, PathCourse.course_id == Course.id)
        .filter(PathCourse.path_id == p.id, Course.archived_at.is_(None))
        .order_by(PathCourse.sort_order)
        .all()
    )
    return {
        "slug": p.slug,
        "title": p.title,
        "career_track": p.career_track,
        "level": p.level,
        "estimated_hours": p.estimated_hours,
        "summary": p.description,
        "outcome": p.outcome,
        "status": p.status,
        "courses": [
            {
                "slug": c.slug,
                "title": c.title,
                "domain": c.domain,
                "level": c.level,
                "estimated_hours": c.estimated_hours,
                "summary": c.summary,
                "status": c.status,
            }
            for c in courses
        ],
    }


@router.get("/courses")
def list_courses(
    domain: str | None = Query(default=None, max_length=80),
    q: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(Course).filter(Course.archived_at.is_(None))
    if domain and domain != "ALL":
        query = query.filter(Course.domain == domain)
    courses = query.order_by(Course.id).all()
    needle = (q or "").strip().lower()
    out: list[dict] = []
    for c in courses:
        if needle and needle not in c.title.lower() and needle not in c.summary.lower():
            continue
        module_ids = [m.id for m in db.query(Module.id).filter(Module.course_id == c.id).all()]
        lesson_slugs = (
            [
                row[0]
                for row in db.query(Lesson.slug)
                .filter(Lesson.module_id.in_(module_ids), Lesson.archived_at.is_(None))
                .order_by(Lesson.sort_order)
                .all()
            ]
            if module_ids
            else []
        )
        out.append(
            {
                "slug": c.slug,
                "title": c.title,
                "domain": c.domain,
                "level": c.level,
                "estimated_hours": c.estimated_hours,
                "summary": c.summary,
                "module_count": len(module_ids),
                "lesson_slugs": lesson_slugs,
                "status": c.status,
                "version": c.version,
            }
        )
    return out


@router.get("/courses/{slug}")
def get_course(slug: str, db: Session = Depends(get_db)) -> dict:
    c = db.query(Course).filter(Course.slug == slug, Course.archived_at.is_(None)).first()
    if c is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course tidak ditemukan.")
    modules = db.query(Module).filter(Module.course_id == c.id).order_by(Module.sort_order).all()
    mod_out: list[dict] = []
    for m in modules:
        lessons = (
            db.query(Lesson)
            .filter(Lesson.module_id == m.id, Lesson.archived_at.is_(None))
            .order_by(Lesson.sort_order)
            .all()
        )
        mod_out.append(
            {
                "slug": m.slug,
                "title": m.title,
                "summary": m.summary,
                "lessons": [
                    {
                        "slug": l.slug,
                        "title": l.title,
                        "summary": l.summary,
                        "level": l.level,
                        "estimated_minutes": l.estimated_minutes,
                        "status": l.status,
                    }
                    for l in lessons
                ],
            }
        )
    return {
        "slug": c.slug,
        "title": c.title,
        "domain": c.domain,
        "level": c.level,
        "estimated_hours": c.estimated_hours,
        "summary": c.summary,
        "status": c.status,
        "version": c.version,
        "modules": mod_out,
    }


@router.get("/lessons/{slug}")
def get_lesson(slug: str, db: Session = Depends(get_db)) -> dict:
    l = db.query(Lesson).filter(Lesson.slug == slug, Lesson.archived_at.is_(None)).first()
    if l is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson tidak ditemukan.")
    mod = db.query(Module).filter(Module.id == l.module_id).first()
    course = db.query(Course).filter(Course.id == mod.course_id).first() if mod else None
    return {
        "id": l.id,
        "slug": l.slug,
        "course_slug": course.slug if course else "",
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


@router.get("/certifications")
def list_certifications(db: Session = Depends(get_db)) -> list[dict]:
    items = db.query(CertificationBlueprint).order_by(CertificationBlueprint.id).all()
    return [
        {
            "code": c.code,
            "vendor": c.vendor,
            "title": c.title,
            "version": c.version,
            "effective_date": c.effective_date,
            "source_url": c.source_url,
            "verification_status": c.verification_status,
            "note": c.note,
            "status": c.status,
        }
        for c in items
    ]


@router.get("/resources")
def list_resources(
    category: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(SourceReference)
    if category and category != "ALL":
        query = query.filter(SourceReference.category == category)
    items = query.order_by(SourceReference.category, SourceReference.source_key).all()
    return [
        {
            "source_id": r.source_key,
            "category": r.category,
            "publisher": r.publisher,
            "title": r.title,
            "url": r.url,
            "version": r.version,
            "license": r.license,
            "last_checked": r.last_checked,
            "next_review_date": r.next_review_date,
            "status": r.status,
            "notes": r.notes,
        }
        for r in items
    ]
