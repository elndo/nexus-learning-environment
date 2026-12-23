"""Phase 5 local synthetic SOC dataset and user-scoped triage integration tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p5.db"))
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


def _register(client: TestClient, username: str, email: str) -> str:
    csrf = client.get("/api/auth/csrf").json()["csrf_token"]
    response = client.post(
        "/api/auth/register",
        json={"username": username, "email": email, "display_name": username, "password": "SafeSecurityPassword!1"},
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 201
    return response.json()["csrf_token"]


def test_synthetic_dataset_builds_timeline_and_explainable_alert(client: TestClient):
    response = client.get("/api/security/datasets/auth-ssh-bruteforce-v1")
    assert response.status_code == 200
    body = response.json()
    assert body["version"] == "1.0"
    assert len(body["events"]) == 7
    assert [event["timestamp"] for event in body["events"]] == sorted(event["timestamp"] for event in body["events"])
    assert sum(event["kind"] == "auth_failure" for event in body["events"]) == 6
    assert len(body["alerts"]) == 1
    alert = body["alerts"][0]
    assert alert["severity"] == "high"
    assert alert["failure_count"] == 6
    assert "does not establish malicious intent" in alert["reasoning"]
    assert alert["mitre_candidates"][0]["technique_id"] == "T1110"
    assert alert["mitre_candidates"][0]["confidence"] == "possible"
    assert alert["mitre_candidates"][0]["source_version"] == "2.8"


def test_alert_evidence_is_limited_to_the_detected_time_window():
    from app.api.routes.security import _build_alerts, _parse_auth_log

    events = _parse_auth_log("\n".join([
        "Dec 22 09:11:58 ubuntu-lab sshd[1]: Failed password for root from 203.0.113.45 port 50001 ssh2",
        "Dec 22 09:12:01 ubuntu-lab sshd[2]: Failed password for root from 203.0.113.45 port 50002 ssh2",
        "Dec 22 09:12:03 ubuntu-lab sshd[3]: Failed password for root from 203.0.113.45 port 50003 ssh2",
        "Dec 22 10:00:00 ubuntu-lab sshd[4]: Failed password for root from 203.0.113.45 port 50004 ssh2",
    ]))
    alert = _build_alerts(events)[0]
    assert alert["failure_count"] == 3
    assert len(alert["event_ids"]) == 3
    assert alert["last_event_at"].endswith("09:12:03")


def test_triage_persists_and_isolated_between_users(client: TestClient):
    csrf = _register(client, "soc_analyst_one", "soc-one@nexus.local")
    dataset = client.get("/api/security/datasets/auth-ssh-bruteforce-v1").json()
    alert_id = dataset["alerts"][0]["alert_id"]
    payload = {
        "dataset_code": "auth-ssh-bruteforce-v1",
        "alert_id": alert_id,
        "scope_acknowledged": True,
        "analyst_assessment": "potential",
        "mitre_assessment": "possible",
        "analyst_notes": "Six failed attempts in a short interval; no matching successful login from this source.",
    }

    missing_csrf = client.post("/api/security/triages", json=payload)
    assert missing_csrf.status_code == 403
    unacknowledged = client.post(
        "/api/security/triages",
        json={**payload, "scope_acknowledged": False},
        headers={"X-CSRF-Token": csrf},
    )
    assert unacknowledged.status_code == 400

    created = client.post("/api/security/triages", json=payload, headers={"X-CSRF-Token": csrf})
    assert created.status_code == 201
    saved = created.json()
    assert saved["alert"]["alert_id"] == alert_id
    assert len(saved["evidence_events"]) == 6

    history = client.get("/api/security/triages")
    assert history.status_code == 200
    assert len(history.json()) == 1
    reopened = client.get(f"/api/security/triages/{saved['id']}")
    assert reopened.status_code == 200
    assert reopened.json()["analyst_notes"] == payload["analyst_notes"]

    _register(client, "soc_analyst_two", "soc-two@nexus.local")
    assert client.get("/api/security/triages").json() == []
    assert client.get(f"/api/security/triages/{saved['id']}").status_code == 404
