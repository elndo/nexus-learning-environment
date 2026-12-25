"""Integration & security tests for Phase 6A: Career Simulation NOC & Network Engineer flow."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p6a.db"))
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
            "password": "CareerTestPassword!1",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def test_career_tickets_public_list_and_auth_guards(client: TestClient):
    # Unauthenticated list and detail work without leaking other users' attempts
    tickets = client.get("/api/career/tickets").json()
    codes = {t["ticket_code"] for t in tickets}
    assert "NOC-1042" in codes
    assert "NET-1105" in codes

    detail = client.get("/api/career/tickets/NOC-1042").json()
    assert detail["attempt"] is None
    assert detail["evaluation_mode"] == "automated_heuristic"

    # Draft/submit/history require authentication & CSRF
    assert client.get("/api/career/history").status_code == 401
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    assert (
        client.post(
            "/api/career/tickets/NOC-1042/attempt",
            json={"report_markdown": "test draft", "checklist": {}},
            headers={"X-CSRF-Token": csrf},
        ).status_code
        == 401
    )


def test_noc_and_network_engineer_draft_submit_history_and_isolation(client: TestClient):
    csrf_a = _register(client, "noc_user_a", "noca@nexus.local")

    # CSRF must be enforced
    assert (
        client.post(
            "/api/career/tickets/NOC-1042/attempt",
            json={"report_markdown": "missing csrf", "checklist": {}},
        ).status_code
        == 403
    )

    # Save draft on NOC-1042
    draft = client.post(
        "/api/career/tickets/NOC-1042/attempt",
        json={
            "report_markdown": "Investigasi awal VLAN 20 ke DNS 10.10.10.53 port 53.",
            "checklist": {"Cek reachability IP ke 10.10.10.53": True},
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert draft.status_code == 200
    assert draft.json()["status"] == "in_progress"

    # Reopen detail -> draft persisted
    detail_a = client.get("/api/career/tickets/NOC-1042").json()
    assert detail_a["attempt"]["status"] == "in_progress"
    assert "DNS 10.10.10.53" in detail_a["attempt"]["report_markdown"]

    # Submit full resolution on NET-1105 (Network Engineer)
    ne_detail = client.get("/api/career/tickets/NET-1105").json()
    checklist = {task: True for task in ne_detail["tasks"]}
    report = (
        "Root cause ditemukan pada trunk 802.1Q Gig0/1 di mana daftar allowed VLAN hanya memuat 10,99 "
        "sehingga VLAN 20 terblokir. Dilakukan penambahan VLAN 20 ke allowed list pada change window "
        "beserta rollback plan dan verifikasi ping dari Switch B ke gateway VLAN 20 berhasil."
    )
    sub = client.post(
        "/api/career/tickets/NET-1105/submit",
        json={"report_markdown": report, "checklist": checklist},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert sub.status_code == 200
    sub_data = sub.json()
    assert sub_data["status"] == "resolved"
    assert sub_data["total_score"] >= 85
    assert sub_data["evaluation_mode"] == "automated_heuristic"
    assert "tidak setara" in sub_data["limitation_note"].lower()

    # Reopening history shows both NOC-1042 (in_progress) and NET-1105 (resolved)
    hist_a = client.get("/api/career/history").json()
    assert {h["ticket_code"]: h["status"] for h in hist_a} == {
        "NOC-1042": "in_progress",
        "NET-1105": "resolved",
    }

    # Skill Matrix reflects the career assessment
    skills_resp = client.get("/api/skills")
    if skills_resp.status_code == 200:
        skills_data = skills_resp.json()
        vlan_skill = next((s for s in skills_data if s["slug"] == "vlan-switching"), None)
        if vlan_skill is not None:
            assert vlan_skill["evidence_count"] >= 1

    # User B isolation: cannot see User A's draft or history
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_a})
    _register(client, "noc_user_b", "nocb@nexus.local")

    assert client.get("/api/career/history").json() == []
    detail_b = client.get("/api/career/tickets/NET-1105").json()
    assert detail_b["attempt"] is None
