"""Integration & security tests for Phase 6D: PCAP/PCAPNG metadata parser, Nmap XML defusedxml, and Content Admin."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p6d.db"))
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
            "password": "ImportsAdminPassword!1",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def _build_tiny_pcap() -> bytes:
    # Global header (little-endian) + 1 synthetic 14-byte Ethernet packet
    gh = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    payload = b"\x00" * 14
    ph = struct.pack("<IIII", 1700000000, 0, len(payload), len(payload))
    return gh + ph + payload


def test_pcap_and_nmap_xml_imports_and_xxe_blocked(client: TestClient):
    csrf_a = _register(client, "import_user_a", "imp_a@nexus.local")

    # Valid PCAP
    pcap_resp = client.post(
        "/api/imports/pcap",
        files={"file": ("lab.pcap", _build_tiny_pcap(), "application/octet-stream")},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert pcap_resp.status_code == 201
    assert pcap_resp.json()["summary"]["packet_count"] == 1
    assert pcap_resp.json()["summary"]["link_type"] == 1

    # Invalid magic bytes rejected
    bad_pcap = client.post(
        "/api/imports/pcap",
        files={"file": ("bad.pcap", b"NOT_A_PCAP_HEADER_DATA_1234", "application/octet-stream")},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert bad_pcap.status_code == 400

    # Valid Nmap XML
    nmap_xml = (
        b'<?xml version="1.0"?>'
        b'<nmaprun scanner="nmap" version="7.95" startstr="2026-12-29">'
        b'<host><status state="up"/><address addr="10.10.20.10" addrtype="ipv4"/>'
        b'<ports><port protocol="tcp" portid="22"><state state="open"/><service name="ssh"/></port></ports>'
        b"</host></nmaprun>"
    )
    nmap_resp = client.post(
        "/api/imports/nmap-xml",
        files={"file": ("lab-scan.xml", nmap_xml, "application/xml")},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert nmap_resp.status_code == 201
    assert nmap_resp.json()["summary"]["host_count"] == 1
    assert nmap_resp.json()["summary"]["hosts"][0]["ports"][0]["port"] == "22"

    # XXE / DTD entity attack MUST be rejected by defusedxml
    xxe_xml = (
        b'<?xml version="1.0"?>'
        b'<!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]>'
        b'<nmaprun scanner="nmap"><host><address addr="&xxe;"/></host></nmaprun>'
    )
    xxe_resp = client.post(
        "/api/imports/nmap-xml",
        files={"file": ("xxe.xml", xxe_xml, "application/xml")},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert xxe_resp.status_code == 400

    # User B isolation
    art_id = nmap_resp.json()["id"]
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_a})
    _register(client, "import_user_b", "imp_b@nexus.local")
    assert client.get("/api/imports").json() == []
    assert client.get(f"/api/imports/{art_id}").status_code == 404


def test_content_admin_lifecycle_versions_media_and_rbac(client: TestClient):
    csrf_admin = _register(client, "admin_gov", "admingov@nexus.local")

    # Verified lesson -> Published by Admin
    pub = client.post(
        "/api/admin/content/lesson/osi-tcpip-encapsulation/transition",
        json={"to_status": "published", "comment": "Reviewed and approved for release"},
        headers={"X-CSRF-Token": csrf_admin},
    )
    assert pub.status_code == 200
    assert pub.json()["to_status"] == "published"

    versions = client.get("/api/admin/content/lesson/osi-tcpip-encapsulation/versions").json()
    assert len(versions) >= 1
    assert "Reviewed and approved" in versions[0]["change_summary"]

    # Media metadata create
    media = client.post(
        "/api/admin/media",
        json={
            "asset_id": "IMG-TEST-001",
            "title": "Test Topology Diagram",
            "license": "Original SVG",
            "alt_text": "Conceptual lab diagram",
            "verification_status": "Verified",
        },
        headers={"X-CSRF-Token": csrf_admin},
    )
    assert media.status_code == 201

    # Learner cannot access admin endpoints
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_admin})
    csrf_learner = _register(client, "plain_learner", "plain@nexus.local")
    assert client.get("/api/admin/content-summary").status_code == 403
    assert (
        client.post(
            "/api/admin/content/lesson/osi-tcpip-encapsulation/transition",
            json={"to_status": "deprecated", "comment": "unauthorized"},
            headers={"X-CSRF-Token": csrf_learner},
        ).status_code
        == 403
    )
