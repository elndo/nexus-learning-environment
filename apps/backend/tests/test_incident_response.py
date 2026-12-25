"""API/security tests for the persisted seven-stage incident workflow."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "incident_test.db"))
    monkeypatch.setenv("NEXUS_SECURE_COOKIES", "false")
    from app.core.security import rate_limiter

    rate_limiter.reset()
    from app.db.session import get_sessionmaker
    from app.main import create_app
    from app.seed import seed_all

    app = create_app()
    with TestClient(app) as test_client:
        with get_sessionmaker()() as db:
            seed_all(db)
        yield test_client


def _register(client: TestClient, name: str) -> str:
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    response = client.post("/api/auth/register", json={
        "username": name,
        "email": f"{name}@nexus.local",
        "display_name": name,
        "password": "SafeIncidentPassword!1",
    }, headers={"X-CSRF-Token": csrf})
    assert response.status_code == 201, response.text
    return response.json()["csrf_token"]


def _create_incident(client: TestClient, csrf: str, title: str = "SOC SSH auth burst") -> dict:
    dataset = client.get("/api/security/datasets/auth-ssh-bruteforce-v1").json()
    triage = client.post("/api/security/triages", json={
        "dataset_code": "auth-ssh-bruteforce-v1",
        "alert_id": dataset["alerts"][0]["alert_id"],
        "scope_acknowledged": True,
        "analyst_assessment": "potential",
        "mitre_assessment": "possible",
        "analyst_notes": "Investigate a synthetic repeated authentication pattern.",
    }, headers={"X-CSRF-Token": csrf})
    assert triage.status_code == 201, triage.text
    response = client.post("/api/incidents/from-triage", json={
        "triage_id": triage.json()["id"], "title": title, "priority": "p2",
    }, headers={"X-CSRF-Token": csrf})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_from_triage_persists_stages_and_evidence(client: TestClient):
    csrf = _register(client, "incident_owner")
    incident = _create_incident(client, csrf)
    reopened = client.get(f"/api/incidents/{incident['id']}")
    assert reopened.status_code == 200
    body = reopened.json()
    assert body["source_alert_id"] == incident["source_alert_id"]
    assert len(body["stages"]) == 7
    assert body["stages"][0]["code"] == "detection"
    assert len(body["evidence"]) == 6
    assert body["evidence"][0]["source_type"] == "triage_event"
    assert client.get("/api/incidents").json()[0]["id"] == incident["id"]


def test_incident_mutations_require_csrf_and_future_checklists_are_locked(client: TestClient):
    csrf = _register(client, "incident_stage_scope")
    incident = _create_incident(client, csrf)
    csrf_missing = client.post(f"/api/incidents/{incident['id']}/notes", json={"body": "This should require a CSRF header."})
    assert csrf_missing.status_code == 403
    future_item = incident["stages"][1]["checklist"][0]
    response = client.patch(f"/api/incidents/{incident['id']}/checklist/{future_item['id']}", json={
        "is_checked": True, "analyst_claim": "This belongs to a future stage and cannot be marked yet.",
    }, headers={"X-CSRF-Token": csrf})
    assert response.status_code == 409


def test_incident_data_survives_application_restart(client: TestClient):
    csrf = _register(client, "incident_persistence")
    incident = _create_incident(client, csrf, "Persisted after restart")
    cookies = dict(client.cookies)
    from app.main import create_app

    with TestClient(create_app()) as restarted_client:
        restarted_client.cookies.update(cookies)
        response = restarted_client.get(f"/api/incidents/{incident['id']}")
        assert response.status_code == 200
        assert response.json()["title"] == "Persisted after restart"
        assert len(response.json()["evidence"]) == 6


def test_csrf_checklist_gate_transition_skip_reason_and_state_validation(client: TestClient):
    csrf = _register(client, "incident_flow")
    incident = _create_incident(client, csrf)
    incident_id = incident["id"]
    detection_items = incident["stages"][0]["checklist"]
    bad_check = client.patch(f"/api/incidents/{incident_id}/checklist/{detection_items[0]['id']}", json={"is_checked": True, "analyst_claim": "short"})
    assert bad_check.status_code == 403
    invalid_claim = client.patch(f"/api/incidents/{incident_id}/checklist/{detection_items[0]['id']}", json={"is_checked": True, "analyst_claim": "short"}, headers={"X-CSRF-Token": csrf})
    assert invalid_claim.status_code == 400
    incomplete = client.post(f"/api/incidents/{incident_id}/transition", json={
        "target_stage": "triage", "completion_statement": "Detection signal and scope have been documented.", "execution_type": "simulated",
    }, headers={"X-CSRF-Token": csrf})
    assert incomplete.status_code == 400

    skip_without_reason = client.post(f"/api/incidents/{incident_id}/transition", json={
        "target_stage": "investigation", "completion_statement": "Moving forward with exception documentation.", "execution_type": "simulated", "exception_reason": "Checklist incomplete by design for this workflow simulation.",
    }, headers={"X-CSRF-Token": csrf})
    assert skip_without_reason.status_code == 400

    skipped = client.post(f"/api/incidents/{incident_id}/transition", json={
        "target_stage": "investigation", "completion_statement": "Investigation begins from the saved synthetic triage evidence.", "execution_type": "simulated", "skip_reason": "Triage stage is skipped for this controlled workflow exercise.", "exception_reason": "Detection checklist was not completed in this exercise.",
    }, headers={"X-CSRF-Token": csrf})
    assert skipped.status_code == 200
    assert skipped.json()["current_stage"] == "investigation"
    assert any(row["transition_type"] == "skip" for row in skipped.json()["status_history"])
    backwards = client.post(f"/api/incidents/{incident_id}/transition", json={
        "target_stage": "triage", "completion_statement": "Trying an invalid backwards transition.", "execution_type": "simulated",
    }, headers={"X-CSRF-Token": csrf})
    assert backwards.status_code == 400


def test_user_isolation_evidence_timeline_and_report(client: TestClient):
    csrf_a = _register(client, "incident_analyst_a")
    incident = _create_incident(client, csrf_a, "Owner A incident")
    incident_id = incident["id"]
    note = client.post(f"/api/incidents/{incident_id}/notes", json={"stage": "investigation", "note_kind": "finding", "body": "Observed evidence is limited to a synthetic auth failure burst."}, headers={"X-CSRF-Token": csrf_a})
    assert note.status_code == 201

    late = client.post(f"/api/incidents/{incident_id}/timeline", json={"stage": "investigation", "event_type": "observation", "title": "Later observation", "occurred_at": "2026-12-23T10:00:00Z"}, headers={"X-CSRF-Token": csrf_a})
    early = client.post(f"/api/incidents/{incident_id}/timeline", json={"stage": "detection", "event_type": "observation", "title": "Earlier observation", "occurred_at": "2026-12-23T09:00:00Z"}, headers={"X-CSRF-Token": csrf_a})
    assert late.status_code == early.status_code == 201
    timeline = client.get(f"/api/incidents/{incident_id}").json()["timeline"]
    titles = [item["title"] for item in timeline]
    assert "Earlier observation" in titles
    assert "Later observation" in titles
    assert titles.index("Earlier observation") < titles.index("Later observation")

    owner_cookies = dict(client.cookies)
    csrf_b = _register(client, "incident_analyst_b")
    assert client.get(f"/api/incidents/{incident_id}").status_code == 404
    assert client.patch(f"/api/incidents/{incident_id}", json={"severity": "critical"}, headers={"X-CSRF-Token": csrf_b}).status_code == 404
    assert client.post(f"/api/incidents/{incident_id}/report", headers={"X-CSRF-Token": csrf_b}).status_code == 404
    assert client.get(f"/api/incidents/{incident_id}/report/export").status_code == 404

    not_owner_evidence = client.post(f"/api/incidents/{incident_id}/evidence", json={"stage": "investigation", "source_type": "triage_event", "source_reference": "auth-0002", "title": "Not yours"}, headers={"X-CSRF-Token": csrf_b})
    assert not_owner_evidence.status_code == 404

    lab_ack = client.put("/api/labs/isolated-chr-ubuntu-baseline/attempt", json={"safety_acknowledged": True}, headers={"X-CSRF-Token": csrf_b})
    assert lab_ack.status_code == 200
    tiny_png = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01" +
                b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00" +
                b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")
    uploaded = client.post("/api/labs/isolated-chr-ubuntu-baseline/evidence", files={"file": ("owner-b.png", tiny_png, "image/png")}, headers={"X-CSRF-Token": csrf_b})
    assert uploaded.status_code == 201
    client.cookies.clear()
    client.cookies.update(owner_cookies)
    cross_owner_lab_evidence = client.post(f"/api/incidents/{incident_id}/evidence", json={"stage": "investigation", "source_type": "lab_evidence", "source_reference": str(uploaded.json()["id"]), "title": "Cross-owner evidence"}, headers={"X-CSRF-Token": csrf_a})
    assert cross_owner_lab_evidence.status_code == 404


def test_assessment_and_report_generation(client: TestClient):
    csrf = _register(client, "incident_reporter")
    incident = _create_incident(client, csrf)
    rubric = ["classification", "investigation", "evidence", "containment", "recovery", "lessons"]
    assessment_too_early = client.put(f"/api/incidents/{incident['id']}/assessment", json={"items": [{"criterion_code": code, "score": 3} for code in rubric]}, headers={"X-CSRF-Token": csrf})
    assert assessment_too_early.status_code == 400

    report = client.post(f"/api/incidents/{incident['id']}/report", headers={"X-CSRF-Token": csrf})
    assert report.status_code == 200
    assert report.json()["report"]["severity"] == "high"
    assert len(report.json()["report"]["timeline"]) >= 1
    assert report.json()["report"]["response_actions"]
    assert client.get(f"/api/incidents/{incident['id']}/report/export").headers["content-type"].startswith("application/json")


def test_all_seven_stages_checklists_assessment_and_close(client: TestClient):
    csrf = _register(client, "incident_lifecycle")
    incident = _create_incident(client, csrf)
    incident_id = incident["id"]
    cannot_close_early = client.post(f"/api/incidents/{incident_id}/close", json={"completion_statement": "Attempt to close before all response stages.", "execution_type": "simulated"}, headers={"X-CSRF-Token": csrf})
    assert cannot_close_early.status_code == 400

    for index, stage in enumerate(incident["stages"]):
        current = client.get(f"/api/incidents/{incident_id}").json()
        active_stage = current["stages"][index]
        for item in active_stage["checklist"]:
            response = client.patch(f"/api/incidents/{incident_id}/checklist/{item['id']}", json={
                "is_checked": True,
                "analyst_claim": f"Analyst recorded context for {item['code']} in controlled simulation.",
            }, headers={"X-CSRF-Token": csrf})
            assert response.status_code == 200, response.text
        if index < len(incident["stages"]) - 1:
            response = client.post(f"/api/incidents/{incident_id}/transition", json={
                "target_stage": incident["stages"][index + 1]["code"],
                "completion_statement": f"Stage {stage['label']} documented; next stage begins.",
                "execution_type": "simulated",
            }, headers={"X-CSRF-Token": csrf})
            assert response.status_code == 200, response.text

    rubric = ["classification", "investigation", "evidence", "containment", "recovery", "lessons"]
    saved = client.put(f"/api/incidents/{incident_id}/assessment", json={"items": [
        {"criterion_code": code, "score": 3, "feedback": "Reasoned and supported by recorded material."}
        for code in rubric
    ]}, headers={"X-CSRF-Token": csrf})
    assert saved.status_code == 200, saved.text
    assert saved.json()["score_percent"] == 75
    closed = client.post(f"/api/incidents/{incident_id}/close", json={
        "completion_statement": "Lessons learned and follow-up recommendations have been documented.",
        "execution_type": "simulated",
    }, headers={"X-CSRF-Token": csrf})
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "closed"
    report = client.post(f"/api/incidents/{incident_id}/report", headers={"X-CSRF-Token": csrf}).json()["report"]
    assert report["assessment"]["score_percent"] == 75
    assert report["interpretation_note"].find("does not independently verify") >= 0
    assert len(report["response_actions"]) >= 8
