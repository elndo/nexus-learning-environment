"""Integration tests for Phase 6C: Skill Matrix scoring, recommendations, user isolation, and portfolio export."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p6c.db"))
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


def _register(tc: TestClient, username: str, email: str) -> str:
    csrf = tc.get("/api/auth/csrf").json()["csrf_token"]
    r = tc.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email,
            "display_name": username,
            "password": "SkillMatrixPassword!1",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def test_skill_matrix_history_recommendations_and_portfolio_export(client: TestClient):
    csrf = _register(client, "skill_user", "skill@nexus.local")

    # Opening/completing a lesson alone must NOT create a scored skill evidence
    prog = client.put(
        "/api/learning/lessons/osi-tcpip-encapsulation/progress",
        json={"status": "completed", "percent_complete": 100},
        headers={"X-CSRF-Token": csrf},
    )
    assert prog.status_code == 200
    initial_matrix = client.get("/api/learning/skills/matrix").json()
    assert all(row["evidence_count"] == 0 for row in initial_matrix)
    assert any(len(row["recommendations"]["lessons"]) > 0 for row in initial_matrix)

    # Submit a career simulation ticket -> appears in skill matrix + portfolio export
    ne_detail = client.get("/api/career/tickets/NET-1105").json()
    sub = client.post(
        "/api/career/tickets/NET-1105/submit",
        json={
            "report_markdown": (
                "Trunk 802.1Q pada Gig0/1 kehilangan VLAN 20 di allowed list. Setelah penambahan dan "
                "verifikasi ping dengan rollback plan siap, konektivitas pulih."
            ),
            "checklist": {t: True for t in ne_detail["tasks"]},
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert sub.status_code == 200

    matrix = client.get("/api/learning/skills/matrix").json()
    vlan = next(r for r in matrix if r["skill_slug"] == "vlan-switching")
    assert vlan["evidence_count"] == 1
    assert vlan["best_score"] >= 80
    assert vlan["evidence"][0]["source_id"] == "NET-1105"

    portfolio = client.get("/api/learning/skills/portfolio")
    assert portfolio.status_code == 200
    assert "attachment" in portfolio.headers["content-disposition"]
    assert portfolio.headers["x-content-type-options"] == "nosniff"
    body = portfolio.json()
    assert body["learner"]["username"] == "skill_user"
    assert len(body["resolved_career_tickets"]) == 1

    # Second user sees empty evidence and empty portfolio
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    _register(client, "skill_other", "other_skill@nexus.local")
    assert all(row["evidence_count"] == 0 for row in client.get("/api/learning/skills/matrix").json())
    assert client.get("/api/learning/skills/portfolio").json()["resolved_career_tickets"] == []
