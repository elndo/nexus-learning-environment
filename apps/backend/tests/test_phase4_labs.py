"""Integration & security tests for Phase 4: labs, safe evidence uploads, path traversal, and subnet calculator."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
    b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
)


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p4.db"))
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
        json={"username": username, "email": email, "display_name": username, "password": "SafeLabPassword!1"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def test_evidence_upload_safety_gate_and_magic_validation(client: TestClient):
    csrf = _register(client, "labuser", "lab@nexus.local")

    # Upload rejected before safety_acknowledged is saved
    r0 = client.post(
        "/api/labs/isolated-chr-ubuntu-baseline/evidence",
        files={"file": ("proof.png", TINY_PNG, "image/png")},
        data={"caption": "before ack"},
        headers={"X-CSRF-Token": csrf},
    )
    assert r0.status_code == 400

    # Acknowledge safety boundary & save rubric
    ra = client.put(
        "/api/labs/isolated-chr-ubuntu-baseline/attempt",
        json={
            "safety_acknowledged": True,
            "checklist_state": {"Adapter NAT & privat terpisah": True},
            "rubric_scores": {"Isolasi jaringan & keamanan": 95, "Akurasi konfigurasi IP": 90},
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert ra.status_code == 200
    assert ra.json()["safety_acknowledged"] is True

    # Reject disallowed executable extension
    bad_ext = client.post(
        "/api/labs/isolated-chr-ubuntu-baseline/evidence",
        files={"file": ("evil.sh", b"echo pwn", "text/plain")},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_ext.status_code == 400

    # Reject spoofed PNG (wrong magic bytes)
    bad_magic = client.post(
        "/api/labs/isolated-chr-ubuntu-baseline/evidence",
        files={"file": ("fake.png", b"NOT_A_PNG_FILE", "image/png")},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad_magic.status_code == 400

    # Valid PNG upload succeeds & downloads safely with attachment + nosniff
    ok = client.post(
        "/api/labs/isolated-chr-ubuntu-baseline/evidence",
        files={"file": ("winbox-real.png", TINY_PNG, "image/png")},
        data={"caption": "Valid proof"},
        headers={"X-CSRF-Token": csrf},
    )
    assert ok.status_code == 201
    ev_id = ok.json()["id"]

    dl = client.get(f"/api/evidence/{ev_id}/download")
    assert dl.status_code == 200
    assert "attachment" in dl.headers["content-disposition"]
    assert dl.headers["x-content-type-options"] == "nosniff"
    assert dl.content == TINY_PNG


def test_lab_template_download_and_path_traversal_blocked(client: TestClient):
    ok = client.get("/api/lab-files/mikrotik-chr-lab-baseline.rsc")
    assert ok.status_code == 200
    assert "attachment" in ok.headers["content-disposition"]

    trav = client.get("/api/lab-files/..%2F..%2FREADME.md")
    assert trav.status_code in {400, 404}


def test_ipv4_subnet_calculator(client: TestClient):
    r = client.post("/api/subnet/calculate", json={"cidr": "10.10.20.14/26"})
    assert r.status_code == 200
    d = r.json()
    assert d["network"] == "10.10.20.0"
    assert d["netmask"] == "255.255.255.192"
    assert d["usable_hosts"] == 62
    assert d["broadcast"] == "10.10.20.63"

    bad = client.post("/api/subnet/calculate", json={"cidr": "999.0.0.0/24"})
    assert bad.status_code == 400
