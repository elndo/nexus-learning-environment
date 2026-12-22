"""Question bank, timed exam runner with immutable attempt snapshots, scoring, and analytics."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user, log_audit, verify_csrf
from app.db.models import (
    Exam,
    ExamAnswer,
    ExamAttempt,
    ExamQuestion,
    Question,
    Skill,
    SkillAssessment,
    User,
)
from app.db.session import get_db

router = APIRouter(prefix="/api", tags=["assessment"])


class SaveAnswerRequest(BaseModel):
    question_code: str = Field(min_length=1, max_length=64)
    selected_labels: list[str] = Field(default_factory=list, max_length=10)
    is_flagged: bool = False


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _finalize_attempt(db: Session, attempt: ExamAttempt, exam: Exam | None) -> ExamAttempt:
    if attempt.status == "submitted":
        return attempt

    snapshot: list[dict] = json.loads(attempt.snapshot_json or "[]")
    answers_map = {
        a.question_code: a
        for a in db.query(ExamAnswer).filter(ExamAnswer.attempt_id == attempt.id).all()
    }

    total_points = 0
    earned_points = 0
    obj_totals: dict[str, list[int]] = {}

    for item in snapshot:
        pts = int(item.get("points", 1))
        total_points += pts
        correct_labels = sorted(opt["label"] for opt in item["options"] if opt["is_correct"])
        ans = answers_map.get(item["code"])
        selected = sorted(json.loads(ans.selected_json)) if ans else []
        is_correct = selected == correct_labels
        if ans is None:
            ans = ExamAnswer(
                attempt_id=attempt.id,
                question_code=item["code"],
                selected_json=json.dumps([]),
                is_flagged=False,
                is_correct=False,
                points_awarded=0,
            )
            db.add(ans)
        else:
            ans.is_correct = is_correct
            ans.points_awarded = pts if is_correct else 0
        if is_correct:
            earned_points += pts

        obj_code = item.get("objective_code", "GEN")
        obj_totals.setdefault(obj_code, [0, 0])
        obj_totals[obj_code][1] += 1
        if is_correct:
            obj_totals[obj_code][0] += 1

    score_pct = round((earned_points / total_points) * 100) if total_points else 0
    pass_mark = exam.pass_score_percent if exam else 70
    attempt.status = "submitted"
    attempt.submitted_at = datetime.now(timezone.utc)
    attempt.score_percent = score_pct
    attempt.passed = score_pct >= pass_mark
    db.commit()
    db.refresh(attempt)

    # Record objective-linked skill assessments from this exam attempt
    skills = db.query(Skill).all()
    for obj_code, (correct, total) in obj_totals.items():
        pct = round((correct / total) * 100) if total else 0
        for sk in skills:
            if sk.related_objective_prefix and obj_code.startswith(sk.related_objective_prefix):
                db.add(
                    SkillAssessment(
                        skill_id=sk.id,
                        user_id=attempt.user_id,
                        source_type="exam_objective",
                        source_id=f"attempt:{attempt.id}:{obj_code}",
                        score_percent=pct,
                        evidence_note=f"Exam attempt #{attempt.id} objective {obj_code} ({correct}/{total})",
                    )
                )
    db.commit()
    return attempt


def _serialize_attempt(db: Session, attempt: ExamAttempt, exam: Exam | None) -> dict:
    snapshot: list[dict] = json.loads(attempt.snapshot_json or "[]")
    answers = {
        a.question_code: a
        for a in db.query(ExamAnswer).filter(ExamAnswer.attempt_id == attempt.id).all()
    }
    is_submitted = attempt.status == "submitted"

    questions_out: list[dict] = []
    obj_stats: dict[str, dict[str, int]] = {}
    for item in snapshot:
        ans = answers.get(item["code"])
        selected = json.loads(ans.selected_json) if ans else []
        opts_out = []
        for opt in item["options"]:
            entry = {"label": opt["label"], "text": opt["text"]}
            if is_submitted:
                entry["is_correct"] = opt["is_correct"]
                entry["distractor_reason"] = opt["distractor_reason"]
            opts_out.append(entry)
        q_payload = {
            "code": item["code"],
            "objective_code": item["objective_code"],
            "difficulty": item["difficulty"],
            "prompt": item["prompt"],
            "points": item["points"],
            "options": opts_out,
            "selected_labels": selected,
            "is_flagged": bool(ans.is_flagged) if ans else False,
        }
        if is_submitted:
            q_payload["is_correct"] = bool(ans.is_correct) if ans else False
            q_payload["explanation_correct"] = item["explanation_correct"]
            q_payload["reference_note"] = item["reference_note"]
            oc = item["objective_code"] or "GEN"
            obj_stats.setdefault(oc, {"correct": 0, "total": 0})
            obj_stats[oc]["total"] += 1
            if q_payload["is_correct"]:
                obj_stats[oc]["correct"] += 1
        questions_out.append(q_payload)

    analytics = [
        {
            "objective_code": code,
            "correct": v["correct"],
            "total": v["total"],
            "accuracy_percent": round((v["correct"] / v["total"]) * 100) if v["total"] else 0,
        }
        for code, v in sorted(obj_stats.items())
    ]

    return {
        "attempt_id": attempt.id,
        "exam_slug": exam.slug if exam else "",
        "exam_title": exam.title if exam else "",
        "status": attempt.status,
        "started_at": attempt.started_at.isoformat(),
        "expires_at": attempt.expires_at.isoformat(),
        "submitted_at": attempt.submitted_at.isoformat() if attempt.submitted_at else None,
        "score_percent": attempt.score_percent,
        "passed": attempt.passed,
        "pass_score_percent": exam.pass_score_percent if exam else 70,
        "questions": questions_out,
        "objective_analytics": analytics if is_submitted else [],
    }


@router.get("/exams")
def list_exams(db: Session = Depends(get_db)) -> list[dict]:
    exams = db.query(Exam).filter(Exam.status == "published").order_by(Exam.id).all()
    out = []
    for e in exams:
        q_count = db.query(ExamQuestion).filter(ExamQuestion.exam_id == e.id).count()
        out.append(
            {
                "slug": e.slug,
                "title": e.title,
                "description": e.description,
                "duration_minutes": e.duration_minutes,
                "pass_score_percent": e.pass_score_percent,
                "question_count": q_count,
            }
        )
    return out


@router.get("/questions")
def list_question_bank(db: Session = Depends(get_db)) -> list[dict]:
    """Public preview of original practice questions (answer keys hidden from list view)."""
    qs = db.query(Question).filter(Question.archived_at.is_(None)).order_by(Question.code).all()
    return [
        {
            "code": q.code,
            "objective_code": q.objective_code,
            "difficulty": q.difficulty,
            "prompt": q.prompt,
            "status": q.status,
            "reference_note": q.reference_note,
        }
        for q in qs
    ]


@router.get("/exams/history")
def exam_history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    attempts = (
        db.query(ExamAttempt)
        .filter(ExamAttempt.user_id == user.id)
        .order_by(ExamAttempt.id.desc())
        .limit(50)
        .all()
    )
    exams_by_id = {e.id: e for e in db.query(Exam).all()}
    return [
        {
            "attempt_id": a.id,
            "exam_slug": exams_by_id[a.exam_id].slug if a.exam_id in exams_by_id else "",
            "exam_title": exams_by_id[a.exam_id].title if a.exam_id in exams_by_id else "",
            "status": a.status,
            "score_percent": a.score_percent,
            "passed": a.passed,
            "started_at": a.started_at.isoformat(),
            "submitted_at": a.submitted_at.isoformat() if a.submitted_at else None,
        }
        for a in attempts
    ]


@router.post("/exams/{slug}/attempts", status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_csrf)])
def start_exam_attempt(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    exam = db.query(Exam).filter(Exam.slug == slug, Exam.status == "published").first()
    if exam is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ujian tidak ditemukan.")
    links = (
        db.query(ExamQuestion, Question)
        .join(Question, Question.id == ExamQuestion.question_id)
        .filter(ExamQuestion.exam_id == exam.id, Question.archived_at.is_(None))
        .order_by(ExamQuestion.sort_order)
        .all()
    )
    if not links:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ujian belum memiliki soal.")

    # Build immutable snapshot capturing exact wording, options, and answer keys right now.
    snapshot = []
    for eq, q in links:
        snapshot.append(
            {
                "code": q.code,
                "objective_code": q.objective_code,
                "difficulty": q.difficulty,
                "prompt": q.prompt,
                "points": eq.points,
                "explanation_correct": q.explanation_correct,
                "reference_note": q.reference_note,
                "options": [
                    {
                        "label": opt.label,
                        "text": opt.text,
                        "is_correct": bool(opt.is_correct),
                        "distractor_reason": opt.distractor_reason,
                    }
                    for opt in q.options
                ],
            }
        )

    now = datetime.now(timezone.utc)
    attempt = ExamAttempt(
        exam_id=exam.id,
        user_id=user.id,
        status="in_progress",
        started_at=now,
        expires_at=now + timedelta(minutes=exam.duration_minutes),
        snapshot_json=json.dumps(snapshot, ensure_ascii=False),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    log_audit(
        db,
        action="exam.attempt_started",
        actor_user_id=user.id,
        resource_type="exam_attempt",
        resource_id=str(attempt.id),
        metadata={"exam_slug": exam.slug},
        ip_address=client_ip(request),
    )
    return _serialize_attempt(db, attempt, exam)


@router.get("/attempts/{attempt_id}")
def get_attempt(
    attempt_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    attempt = (
        db.query(ExamAttempt)
        .filter(ExamAttempt.id == attempt_id, ExamAttempt.user_id == user.id)
        .first()
    )
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt ujian tidak ditemukan.")
    exam = db.query(Exam).filter(Exam.id == attempt.exam_id).first()
    if attempt.status == "in_progress" and _ensure_utc(attempt.expires_at) <= datetime.now(timezone.utc):
        attempt = _finalize_attempt(db, attempt, exam)
    return _serialize_attempt(db, attempt, exam)


@router.patch("/attempts/{attempt_id}/answers", dependencies=[Depends(verify_csrf)])
def save_attempt_answer(
    attempt_id: int,
    payload: SaveAnswerRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    attempt = (
        db.query(ExamAttempt)
        .filter(ExamAttempt.id == attempt_id, ExamAttempt.user_id == user.id)
        .first()
    )
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt ujian tidak ditemukan.")
    exam = db.query(Exam).filter(Exam.id == attempt.exam_id).first()
    if attempt.status == "submitted":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ujian sudah disubmit.")
    if _ensure_utc(attempt.expires_at) <= datetime.now(timezone.utc):
        _finalize_attempt(db, attempt, exam)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Waktu ujian telah habis.")

    snapshot_codes = {item["code"] for item in json.loads(attempt.snapshot_json or "[]")}
    if payload.question_code not in snapshot_codes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Kode soal tidak ada pada snapshot ujian.")

    ans = (
        db.query(ExamAnswer)
        .filter(ExamAnswer.attempt_id == attempt.id, ExamAnswer.question_code == payload.question_code)
        .first()
    )
    if ans is None:
        ans = ExamAnswer(
            attempt_id=attempt.id,
            question_code=payload.question_code,
            selected_json=json.dumps(sorted(set(payload.selected_labels))),
            is_flagged=payload.is_flagged,
        )
        db.add(ans)
    else:
        ans.selected_json = json.dumps(sorted(set(payload.selected_labels)))
        ans.is_flagged = payload.is_flagged
    db.commit()
    return {"ok": True, "question_code": payload.question_code, "selected_labels": sorted(set(payload.selected_labels)), "is_flagged": payload.is_flagged}


@router.post("/attempts/{attempt_id}/submit", dependencies=[Depends(verify_csrf)])
def submit_attempt(
    attempt_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    attempt = (
        db.query(ExamAttempt)
        .filter(ExamAttempt.id == attempt_id, ExamAttempt.user_id == user.id)
        .first()
    )
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt ujian tidak ditemukan.")
    exam = db.query(Exam).filter(Exam.id == attempt.exam_id).first()
    attempt = _finalize_attempt(db, attempt, exam)
    log_audit(
        db,
        action="exam.attempt_submitted",
        actor_user_id=user.id,
        resource_type="exam_attempt",
        resource_id=str(attempt.id),
        metadata={"score_percent": attempt.score_percent, "passed": attempt.passed},
        ip_address=client_ip(request),
    )
    return _serialize_attempt(db, attempt, exam)
