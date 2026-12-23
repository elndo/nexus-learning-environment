"""Integration tests for Phase 3: learning progress/notes/bookmarks and immutable exam snapshots."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p3.db"))
    monkeypatch.setenv("NEXUS_SECURE_COOKIES", "false")

    from app.core.security import rate_limiter

    rate_limiter.reset()

    from app.db.session import get_sessionmaker
    from app.main import create_app
    from app.seed import seed_all

    app = create_app()
    with TestClient(app) as tc:
        with get_sessionmaker()() as db:
            seed_all(db)
        yield tc


def _register_and_get_csrf(tc: TestClient, username: str, email: str) -> str:
    csrf = tc.get("/api/auth/csrf").json()["csrf_token"]
    r = tc.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email,
            "display_name": username,
            "password": "StrongTestPassword!123",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def test_learning_progress_notes_bookmarks_and_isolation(client: TestClient):
    csrf_a = _register_and_get_csrf(client, "user_a", "a@nexus.local")

    # Save progress, note, bookmark
    rp = client.put(
        "/api/learning/lessons/osi-tcpip-encapsulation/progress",
        json={"status": "completed", "percent_complete": 100},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert rp.status_code == 200
    assert rp.json()["status"] == "completed"

    rn = client.put(
        "/api/learning/notes/lesson/osi-tcpip-encapsulation",
        json={"content_markdown": "Catatan pribadi user A"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert rn.status_code == 200

    rb = client.post(
        "/api/learning/bookmarks/toggle",
        json={"target_type": "lesson", "target_id": "osi-tcpip-encapsulation"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert rb.status_code == 200
    assert rb.json()["bookmarked"] is True

    # Logout & register user B -> must NOT see user A's notes or bookmarks
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_a})
    _register_and_get_csrf(client, "user_b", "b@nexus.local")

    note_b = client.get("/api/learning/notes/lesson/osi-tcpip-encapsulation").json()
    assert note_b["content_markdown"] == ""
    assert client.get("/api/learning/bookmarks").json() == []
    assert client.get("/api/learning/progress").json() == []


def test_exam_snapshot_immutability_and_analytics(client: TestClient):
    from app.db.models import Question, QuestionOption
    from app.db.session import get_sessionmaker

    csrf = _register_and_get_csrf(client, "exam_user", "exam@nexus.local")
    exams = client.get("/api/exams").json()
    assert len(exams) >= 1
    slug = exams[0]["slug"]

    # Start attempt -> captures immutable snapshot
    start = client.post(f"/api/exams/{slug}/attempts", headers={"X-CSRF-Token": csrf})
    assert start.status_code == 201
    attempt = start.json()
    aid = attempt["attempt_id"]

    # Answer keys MUST be hidden while in_progress
    assert "is_correct" not in attempt["questions"][0]["options"][0]

    # Pick original correct answers
    correct_picks = {
        "Q-NET-001": ["B"],
        "Q-NET-002": ["C"],
        "Q-LNX-001": ["A"],
        "Q-SEC-001": ["A"],
        "Q-SEC-002": ["B"],
        "Q-OWASP-A01": ["B"],
        "Q-OWASP-A05": ["B"],
        "Q-OWASP-A07": ["B"],
        "Q-OWASP-A09": ["B"],
        "Q-WSTG-SCOPE": ["B"],
    }
    for code, labels in correct_picks.items():
        r = client.patch(
            f"/api/attempts/{aid}/answers",
            json={"question_code": code, "selected_labels": labels, "is_flagged": code == "Q-NET-002"},
            headers={"X-CSRF-Token": csrf},
        )
        assert r.status_code == 200

    # Mutate Q-NET-001 answer key in DB AFTER attempt started!
    with get_sessionmaker()() as db:
        q = db.query(Question).filter(Question.code == "Q-NET-001").first()
        for opt in q.options:
            opt.is_correct = opt.label == "A"
        db.commit()

    # Submit must still grade using the original snapshot -> 100%!
    submitted = client.post(f"/api/attempts/{aid}/submit", headers={"X-CSRF-Token": csrf})
    assert submitted.status_code == 200
    result = submitted.json()
    assert result["status"] == "submitted"
    assert result["score_percent"] == 100
    assert result["passed"] is True
    assert len(result["objective_analytics"]) >= 4

    hist = client.get("/api/exams/history").json()
    assert len(hist) == 1
    assert hist[0]["score_percent"] == 100

    # Ownership check: second user cannot view first user's attempt
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    _register_and_get_csrf(client, "other_user", "other@nexus.local")
    assert client.get(f"/api/attempts/{aid}").status_code == 404
