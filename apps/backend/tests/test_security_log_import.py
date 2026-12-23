"""Parser and API security tests for bounded user-owned security log imports."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.security_logs import LogImportError, parse_uploaded_log


AUTH_LOG = b"\n".join([
    b"Dec 22 09:11:58 ubuntu-lab sshd[4098]: Failed password for root from 203.0.113.45 port 52408 ssh2",
    b"Dec 22 09:12:01 ubuntu-lab sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 52411 ssh2",
    b"Dec 22 09:12:03 ubuntu-lab sshd[4104]: Failed password for root from 203.0.113.45 port 52412 ssh2",
])


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "security_import_test.db"))
    monkeypatch.setenv("NEXUS_SECURE_COOKIES", "false")
    monkeypatch.setenv("NEXUS_MAX_SECURITY_LOG_BYTES", str(2 * 1024 * 1024))
    from app.core.security import rate_limiter

    rate_limiter.reset()
    from app.db.session import get_sessionmaker
    from app.main import create_app
    from app.seed import seed_all

    with TestClient(create_app()) as test_client:
        with get_sessionmaker()() as db:
            seed_all(db)
        yield test_client


def _register(client: TestClient, username: str) -> str:
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    response = client.post("/api/auth/register", json={
        "username": username, "email": f"{username}@nexus.local", "display_name": username,
        "password": "SafeLogImportPassword!1",
    }, headers={"X-CSRF-Token": token})
    assert response.status_code == 201, response.text
    return response.json()["csrf_token"]


def _file(content: bytes = AUTH_LOG, name: str = "auth.log"):
    return {"file": (name, content, "text/plain")}


def test_auth_log_preview_parses_and_normalizes_timestamp():
    parsed = parse_uploaded_log(AUTH_LOG, "../auth.log", 4096)
    assert parsed["original_filename"] == "auth.log"
    assert parsed["source_format"] == "linux_authlog"
    assert parsed["event_count"] == 3
    assert parsed["summary"]["auth_failure"] == 3
    assert parsed["events"][0]["timestamp"].endswith("Z")
    assert parsed["events"][0]["source_ip"] == "203.0.113.45"


def test_jsonl_schema_and_malformed_records_are_explicit():
    body = b'{"timestamp":"2026-12-23T09:00:00+07:00","event_type":"auth_failure","source_ip":"203.0.113.45","username":"root","message":"failed login"}\nnot json'
    parsed = parse_uploaded_log(body, "events.jsonl", 4096)
    assert parsed["source_format"] == "jsonl"
    assert parsed["events"][0]["timestamp"] == "2026-12-23T02:00:00Z"
    assert parsed["unparsed_count"] == 1
    assert parsed["events"][1]["kind"] == "unparsed"


@pytest.mark.parametrize(
    ("content", "filename", "limit", "code"),
    [
        (b"a,b\n1,2", "logs.csv", 4096, "unsupported_extension"),
        (b"\xff\xfe", "auth.log", 4096, "invalid_encoding"),
        (b"\x00binary", "auth.log", 4096, "binary_content"),
        (b"x" * 4097, "auth.log", 8192, "line_too_long"),
        (b"short", "auth.log", 4, "file_too_large"),
        (b"garbage", "auth.log", 4096, "unsupported_format"),
    ],
)
def test_parser_rejects_invalid_or_unsupported_input(content: bytes, filename: str, limit: int, code: str):
    with pytest.raises(LogImportError) as error:
        parse_uploaded_log(content, filename, limit)
    assert error.value.code == code


def test_parser_enforces_line_count_and_reports_partial_malformed_log():
    with pytest.raises(LogImportError) as error:
        parse_uploaded_log((b"bad\n" * 10_001), "many.log", 1_000_000)
    assert error.value.code == "too_many_lines"
    partial = parse_uploaded_log(AUTH_LOG + b"\nthis line is malformed", "partial.log", 4096)
    assert partial["unparsed_count"] == 1
    assert partial["event_count"] == 4


def test_import_preview_persistence_triage_integration_and_owner_isolation(client: TestClient):
    csrf_a = _register(client, "import_owner_a")
    preview = client.post("/api/security/imports/preview", files=_file(name="..\\auth.log"), headers={"X-CSRF-Token": csrf_a})
    assert preview.status_code == 200, preview.text
    assert preview.json()["source_format"] == "linux_authlog"
    assert preview.json()["event_count"] == 3
    assert len(preview.json()["alerts"]) == 1

    missing_csrf = client.post("/api/security/imports", files=_file())
    assert missing_csrf.status_code == 403
    imported = client.post("/api/security/imports", files=_file(name="../../auth.log"), headers={"X-CSRF-Token": csrf_a})
    assert imported.status_code == 201, imported.text
    dataset = imported.json()
    assert dataset["original_filename"] == "auth.log"
    assert dataset["event_count"] == 3
    assert client.get("/api/security/imports").json()[0]["dataset_code"] == dataset["dataset_code"]
    reopened = client.get(f"/api/security/imports/{dataset['id']}")
    assert reopened.status_code == 200
    assert reopened.json()["events"][0]["timestamp"].endswith("Z")

    triage = client.post("/api/security/triages", json={
        "dataset_code": dataset["dataset_code"], "alert_id": dataset["alerts"][0]["alert_id"],
        "scope_acknowledged": True, "analyst_assessment": "potential", "mitre_assessment": "possible",
        "analyst_notes": "Review imported local log evidence.",
    }, headers={"X-CSRF-Token": csrf_a})
    assert triage.status_code == 201, triage.text
    assert triage.json()["dataset_code"] == dataset["dataset_code"]
    assert len(triage.json()["evidence_events"]) == 3
    export = client.get(f"/api/security/imports/{dataset['id']}/export")
    assert export.status_code == 200
    assert "attachment" in export.headers["content-disposition"]

    owner_a_cookies = dict(client.cookies)
    _register(client, "import_owner_b")
    assert client.get("/api/security/imports").json() == []
    assert client.get(f"/api/security/imports/{dataset['id']}").status_code == 404
    forbidden_triage = client.post("/api/security/triages", json={
        "dataset_code": dataset["dataset_code"], "alert_id": dataset["alerts"][0]["alert_id"],
        "scope_acknowledged": True, "analyst_assessment": "potential", "mitre_assessment": "possible",
    }, headers={"X-CSRF-Token": client.cookies.get("nexus_csrf", "")})
    assert forbidden_triage.status_code == 404

    from app.main import create_app
    with TestClient(create_app()) as restarted:
        restarted.cookies.update(owner_a_cookies)
        persisted = restarted.get(f"/api/security/imports/{dataset['id']}")
        assert persisted.status_code == 200
        assert persisted.json()["import"]["sha256_checksum"] == dataset["sha256_checksum"]


def test_upload_api_rejects_oversized_body_and_unsupported_file(client: TestClient):
    csrf = _register(client, "import_validation")
    oversized = client.post("/api/security/imports/preview", files=_file(b"x" * (2 * 1024 * 1024 + 1)), headers={"X-CSRF-Token": csrf})
    assert oversized.status_code == 413
    unsupported = client.post("/api/security/imports/preview", files=_file(b"<xml/>", "report.xml"), headers={"X-CSRF-Token": csrf})
    assert unsupported.status_code == 400
