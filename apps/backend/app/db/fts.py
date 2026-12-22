"""SQLite FTS5 search index helpers using parameterized SQL queries."""

from __future__ import annotations

import re

from sqlalchemy import text
from sqlalchemy.orm import Session

CREATE_FTS_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
    entity_type,
    entity_id UNINDEXED,
    title,
    summary,
    body,
    tags,
    tokenize='unicode61'
);
"""


def ensure_fts_table(db: Session) -> None:
    db.execute(text(CREATE_FTS_SQL))
    db.commit()


def rebuild_fts_index(db: Session) -> int:
    from app.db.models import CareerTicket, Course, Lab, Lesson, Question, SourceReference

    ensure_fts_table(db)
    db.execute(text("DELETE FROM search_index"))

    rows: list[dict[str, str]] = []
    for c in db.query(Course).filter(Course.archived_at.is_(None)).all():
        rows.append(
            {
                "entity_type": "course",
                "entity_id": c.slug,
                "title": c.title,
                "summary": c.summary,
                "body": f"{c.domain} {c.level}",
                "tags": c.domain,
            }
        )
    for l in db.query(Lesson).filter(Lesson.archived_at.is_(None)).all():
        rows.append(
            {
                "entity_type": "lesson",
                "entity_id": l.slug,
                "title": l.title,
                "summary": l.summary,
                "body": f"{l.sections_json} {l.glossary_json} {l.real_world_context}",
                "tags": f"{l.domain} {l.level}",
            }
        )
    for lab in db.query(Lab).all():
        rows.append(
            {
                "entity_type": "lab",
                "entity_id": lab.slug,
                "title": f"{lab.lab_code} {lab.title}",
                "summary": lab.summary,
                "body": f"{lab.trust_boundary} {lab.steps_json} {lab.mitre_techniques_json}",
                "tags": f"{lab.domain} {lab.level}",
            }
        )
    for q in db.query(Question).filter(Question.archived_at.is_(None)).all():
        rows.append(
            {
                "entity_type": "question",
                "entity_id": q.code,
                "title": q.code,
                "summary": q.prompt,
                "body": q.explanation_correct,
                "tags": f"{q.objective_code} {q.difficulty}",
            }
        )
    for t in db.query(CareerTicket).all():
        rows.append(
            {
                "entity_type": "ticket",
                "entity_id": t.ticket_code,
                "title": f"{t.ticket_code} {t.title}",
                "summary": t.summary,
                "body": f"{t.context} {t.sample_log}",
                "tags": f"{t.role_track} {t.priority}",
            }
        )
    for ref in db.query(SourceReference).all():
        rows.append(
            {
                "entity_type": "resource",
                "entity_id": ref.source_key,
                "title": ref.title,
                "summary": f"{ref.publisher} ({ref.category})",
                "body": ref.notes,
                "tags": ref.category,
            }
        )

    if rows:
        db.execute(
            text(
                """
                INSERT INTO search_index (entity_type, entity_id, title, summary, body, tags)
                VALUES (:entity_type, :entity_id, :title, :summary, :body, :tags)
                """
            ),
            rows,
        )
    db.commit()
    return len(rows)


def _sanitize_fts_query(raw: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9_.-]+", raw.strip())
    if not tokens:
        return ""
    return " AND ".join(f'"{tok}"*' for tok in tokens[:8])


def search_fts(db: Session, query: str, limit: int = 25) -> list[dict[str, str]]:
    ensure_fts_table(db)
    safe_q = _sanitize_fts_query(query)
    if not safe_q:
        return []
    result = db.execute(
        text(
            """
            SELECT entity_type, entity_id, title, summary, tags
            FROM search_index
            WHERE search_index MATCH :q
            ORDER BY rank
            LIMIT :limit
            """
        ),
        {"q": safe_q, "limit": max(1, min(limit, 50))},
    ).fetchall()
    return [
        {
            "entity_type": row[0],
            "entity_id": row[1],
            "title": row[2],
            "summary": row[3],
            "tags": row[4],
        }
        for row in result
    ]
