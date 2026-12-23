"""Phase 5 security-lab catalog and scored Skill Matrix integration tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "security-labs.db"))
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


def _register(tc: TestClient, username: str = "lab_assessor", email: str = "lab-assessor@nexus.local") -> str:
    token = tc.get("/api/auth/csrf").json()["csrf_token"]
    response = tc.post("/api/auth/register", json={"username": username, "email": email, "display_name": username, "password": "SafeLabPassword!1"}, headers={"X-CSRF-Token": token})
    assert response.status_code == 201
    return response.json()["csrf_token"]


def test_security_labs_have_complete_scope_evidence_verification_and_references(client: TestClient):
    labs = client.get("/api/labs").json()
    security_labs = [lab for lab in labs if lab["is_isolated_security_lab"]]
    assert len(security_labs) >= 21
    for lab in security_labs:
        assert lab["lab_code"] and lab["title"] and lab["objectives"]
        assert lab["prerequisites"] and lab["estimated_minutes"] > 0
        assert lab["trust_boundary"] and lab["safety_note"]
        assert lab["starting_configuration"] and lab["steps"]
        assert all(step["expected"] for step in lab["steps"])
        assert lab["troubleshooting"] and lab["evidence_requirements"]
        assert lab["verification"] and lab["reset_steps"] and lab["rubric"] and lab["references"]
        assert all(ref["url"].startswith("https://") for ref in lab["references"])
    pcap = client.get("/api/lab-files/nexus-synthetic-icmp.pcap")
    assert pcap.status_code == 200 and pcap.content[:4] in {b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4"}
    nmap = client.get("/api/lab-files/nmap-synthetic-interpretation.xml")
    assert nmap.status_code == 200 and b"192.0.2.10" in nmap.content and b"no network scan was run" in nmap.content
    cases = client.get("/api/lab-files/web-security-case-fixtures.json")
    assert cases.status_code == 200 and cases.json()["synthetic"] is True


def test_lab_completion_requires_scored_rubric_and_updates_owned_skill_matrix(client: TestClient):
    csrf = _register(client)
    slug = "netsec-nmap-interpretation"
    detail = client.get(f"/api/labs/{slug}").json()
    rubric = {item["criterion"]: 88 for item in detail["rubric"]}
    denied = client.put(f"/api/labs/{slug}/attempt", json={"safety_acknowledged": True, "mark_completed": True}, headers={"X-CSRF-Token": csrf})
    assert denied.status_code == 400

    response = client.put(f"/api/labs/{slug}/attempt", json={"safety_acknowledged": True, "checklist_state": {"Scope": True}, "rubric_scores": rubric, "mark_completed": True}, headers={"X-CSRF-Token": csrf})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    matrix = client.get("/api/learning/skills/matrix").json()
    network_skill = next(item for item in matrix if item["skill_slug"] == "network-security")
    assert network_skill["best_score"] == 88
    assert network_skill["evidence_count"] == 1
    assert network_skill["evidence"][0]["source_id"] == detail["lab_code"]
    assert client.get(f"/api/labs/{slug}/attempt").json()["score_percent"] == 88
    _register(client, "lab_observer", "lab-observer@nexus.local")
    observer_matrix = client.get("/api/learning/skills/matrix").json()
    assert all(item["evidence_count"] == 0 and item["best_score"] is None for item in observer_matrix)


def test_lesson_completion_does_not_create_skill_assessment(client: TestClient):
    csrf = _register(client)
    result = client.put("/api/learning/lessons/owasp-2025-a01/progress", json={"status": "completed", "percent_complete": 100}, headers={"X-CSRF-Token": csrf})
    assert result.status_code == 200
    matrix = client.get("/api/learning/skills/matrix").json()
    assert all(row["evidence_count"] == 0 and row["best_score"] is None for row in matrix)
