"""Phase 7C integration journey across NEXUS learner workflows."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    backups_dir = tmp_path / "backups"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p7c.db"))
    monkeypatch.setenv("NEXUS_BACKUPS_DIR", str(backups_dir))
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


def _register_first_user(tc: TestClient) -> str:
    csrf = tc.get("/api/auth/csrf").json()["csrf_token"]
    response = tc.post(
        "/api/auth/register",
        json={
            "username": "phase7c_learner",
            "email": "phase7c@nexus.local",
            "display_name": "Phase 7C Learner",
            "password": "Phase7cJourneyPassword!1",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 201
    return response.json()["csrf_token"]


def test_full_local_learning_and_career_journey(client: TestClient):
    # First-run registration creates the local admin account used by backup flows.
    csrf = _register_first_user(client)
    current_user = client.get("/api/auth/me")
    assert current_user.status_code == 200
    assert {"admin", "editor", "learner"} <= set(current_user.json()["roles"])

    # Browse a learning path, then record lesson progress, note, and bookmark.
    paths = client.get("/api/paths")
    assert paths.status_code == 200
    path = next(item for item in paths.json() if item["course_slugs"])
    path_detail = client.get(f"/api/paths/{path['slug']}")
    assert path_detail.status_code == 200
    course_slug = path_detail.json()["courses"][0]["slug"]
    course_detail = client.get(f"/api/courses/{course_slug}")
    assert course_detail.status_code == 200
    lesson_slug = course_detail.json()["modules"][0]["lessons"][0]["slug"]
    lesson = client.get(f"/api/lessons/{lesson_slug}")
    assert lesson.status_code == 200
    progress = client.put(
        f"/api/learning/lessons/{lesson_slug}/progress",
        json={"status": "completed", "percent_complete": 100},
        headers={"X-CSRF-Token": csrf},
    )
    assert progress.status_code == 200
    note = client.put(
        f"/api/learning/notes/lesson/{lesson_slug}",
        json={"content_markdown": "Phase 7C journey note before backup."},
        headers={"X-CSRF-Token": csrf},
    )
    assert note.status_code == 200
    bookmark = client.post(
        "/api/learning/bookmarks/toggle",
        json={"target_type": "lesson", "target_id": lesson_slug},
        headers={"X-CSRF-Token": csrf},
    )
    assert bookmark.status_code == 200
    assert bookmark.json()["bookmarked"] is True

    # Start, answer, and submit a seeded exam using the attempt's question snapshot.
    exams = client.get("/api/exams")
    assert exams.status_code == 200
    exam = exams.json()[0]
    started = client.post(
        f"/api/exams/{exam['slug']}/attempts", headers={"X-CSRF-Token": csrf}
    )
    assert started.status_code == 201
    attempt = started.json()
    attempt_id = attempt["attempt_id"]
    for question in attempt["questions"]:
        answer = client.patch(
            f"/api/attempts/{attempt_id}/answers",
            json={
                "question_code": question["code"],
                "selected_labels": [question["options"][0]["label"]],
                "is_flagged": False,
            },
            headers={"X-CSRF-Token": csrf},
        )
        assert answer.status_code == 200
    submitted = client.post(
        f"/api/attempts/{attempt_id}/submit", headers={"X-CSRF-Token": csrf}
    )
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"

    # Complete a scoped lab with its own checklist and full rubric, then attach evidence.
    lab_slug = "isolated-chr-ubuntu-baseline"
    lab_response = client.get(f"/api/labs/{lab_slug}")
    assert lab_response.status_code == 200
    lab = lab_response.json()
    checklist_state = {item: True for item in lab["checklist"]}
    rubric_scores = {item["criterion"]: 90 for item in lab["rubric"]}
    lab_attempt = client.put(
        f"/api/labs/{lab_slug}/attempt",
        json={
            "safety_acknowledged": True,
            "checklist_state": checklist_state,
            "rubric_scores": rubric_scores,
            "self_notes": "Completed in the isolated local lab workflow.",
            "mark_completed": True,
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert lab_attempt.status_code == 200
    assert lab_attempt.json()["status"] == "completed"

    evidence = client.post(
        f"/api/labs/{lab_slug}/evidence",
        files={"file": ("phase7c-evidence.txt", b"Synthetic local lab evidence.\n", "text/plain")},
        data={"caption": "Phase 7C integration evidence"},
        headers={"X-CSRF-Token": csrf},
    )
    assert evidence.status_code == 201
    assert client.get(f"/api/labs/{lab_slug}/attempt").json()["evidence"][0]["id"] == evidence.json()["id"]

    # Submit a career ticket and verify the scored evidence appears in the skill portfolio.
    ticket = client.get("/api/career/tickets/NET-1105")
    assert ticket.status_code == 200
    submitted_ticket = client.post(
        "/api/career/tickets/NET-1105/submit",
        json={
            "report_markdown": (
                "Trunk 802.1Q pada Gig0/1 kehilangan VLAN 20 di allowed list. "
                "Setelah penambahan dan verifikasi ping dengan rollback plan siap, "
                "konektivitas pulih."
            ),
            "checklist": {task: True for task in ticket.json()["tasks"]},
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert submitted_ticket.status_code == 200
    assert submitted_ticket.json()["status"] == "resolved"

    matrix = client.get("/api/learning/skills/matrix")
    assert matrix.status_code == 200
    assert any(row["evidence_count"] > 0 for row in matrix.json())
    portfolio = client.get("/api/learning/skills/portfolio")
    assert portfolio.status_code == 200
    assert portfolio.json()["learner"]["username"] == "phase7c_learner"
    assert len(portfolio.json()["resolved_career_tickets"]) == 1

    # Back up the completed journey, mutate its note, then restore the saved state.
    backup = client.post(
        "/api/backups", json={"include_evidence": True}, headers={"X-CSRF-Token": csrf}
    )
    assert backup.status_code == 201
    filename = backup.json()["filename"]
    verified = client.post(
        f"/api/backups/{filename}/verify", headers={"X-CSRF-Token": csrf}
    )
    assert verified.status_code == 200
    assert verified.json()["integrity_ok"] is True

    changed_note = client.put(
        f"/api/learning/notes/lesson/{lesson_slug}",
        json={"content_markdown": "Changed after backup."},
        headers={"X-CSRF-Token": csrf},
    )
    assert changed_note.status_code == 200
    restored = client.post(
        "/api/backups/restore",
        json={"filename": filename, "confirm_overwrite": True},
        headers={"X-CSRF-Token": csrf},
    )
    assert restored.status_code == 200
    restored_note = client.get(f"/api/learning/notes/lesson/{lesson_slug}")
    assert restored_note.status_code == 200
    assert restored_note.json()["content_markdown"] == "Phase 7C journey note before backup."

    # Download a public, PII-free offline pack for a course in the selected path.
    offline_pack = client.get(f"/api/offline/packs/{course_slug}")
    assert offline_pack.status_code == 200
    assert offline_pack.json()["contains_user_data"] is False
    assert offline_pack.json()["lessons"]
