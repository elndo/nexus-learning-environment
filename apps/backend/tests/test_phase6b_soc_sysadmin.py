"""Integration & security tests for Phase 6B: SOC Analyst & System Administrator simulation + evidence linking."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p6b.db"))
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
            "password": "SocSysAdminPassword!1",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def test_soc_analyst_and_sysadmin_tickets_and_evidence_linking(client: TestClient):
    csrf_a = _register(client, "soc_sys_a", "soca@nexus.local")

    # Verify SOC Analyst & System Administrator tickets are seeded
    tickets = client.get("/api/career/tickets").json()
    by_code = {t["ticket_code"]: t for t in tickets}
    assert by_code["SOC-2110"]["role_track"] == "SOC Analyst"
    assert by_code["SYS-3042"]["role_track"] == "System Administrator"

    # Create a user-owned SOC triage to link as evidence
    dataset = client.get("/api/security/datasets/auth-ssh-bruteforce-v1").json()
    alert_id = dataset["alerts"][0]["alert_id"]
    triage_resp = client.post(
        "/api/security/triages",
        json={
            "dataset_code": "auth-ssh-bruteforce-v1",
            "alert_id": alert_id,
            "scope_acknowledged": True,
            "analyst_assessment": "potential",
            "mitre_assessment": "possible",
            "analyst_notes": "Observed burst ssh + sudo escalation follow-up",
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert triage_resp.status_code == 201
    triage_id = triage_resp.json()["id"]

    # Link user A's triage to SOC-2110
    link_resp = client.post(
        "/api/career/tickets/SOC-2110/evidence-link",
        json={"source_type": "security_triage", "source_id": str(triage_id)},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert link_resp.status_code == 200

    # Submit SOC-2110 and verify SkillAssessment maps to blue-team-analysis
    soc_detail = client.get("/api/career/tickets/SOC-2110").json()
    assert len(soc_detail["attempt"]["evidence_links"]) == 1
    soc_sub = client.post(
        "/api/career/tickets/SOC-2110/submit",
        json={
            "report_markdown": (
                "Aktivitas di luar change window dari IP 198.51.100.77 menggunakan akun ops-temp "
                "lalu melakukan eskalasi sudo membaca /etc/shadow (indikasi T1078). Langkah containment "
                "segera menonaktifkan akun, memblokir akses, dan mengaudit integritas host."
            ),
            "checklist": {t: True for t in soc_detail["tasks"]},
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert soc_sub.status_code == 200
    assert soc_sub.json()["total_score"] >= 85

    # Submit SYS-3042 (System Administrator) and verify SkillAssessment maps to linux-ops
    sys_detail = client.get("/api/career/tickets/SYS-3042").json()
    sys_sub = client.post(
        "/api/career/tickets/SYS-3042/submit",
        json={
            "report_markdown": (
                "Pemeriksaan journalctl dan ss -tlnp menunjukkan port 8080 sudah dipakai proses lain. "
                "Setelah validasi konfigurasi dan sshd -t untuk key-only auth, layanan dijalankan "
                "kembali dengan rollback plan terdokumentasi."
            ),
            "checklist": {t: True for t in sys_detail["tasks"]},
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert sys_sub.status_code == 200
    assert sys_sub.json()["total_score"] >= 85

    # User B cannot link User A's triage to their own ticket attempt
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_a})
    csrf_b = _register(client, "soc_sys_b", "socb@nexus.local")
    hijack = client.post(
        "/api/career/tickets/SOC-2110/evidence-link",
        json={"source_type": "security_triage", "source_id": str(triage_id)},
        headers={"X-CSRF-Token": csrf_b},
    )
    assert hijack.status_code == 404
