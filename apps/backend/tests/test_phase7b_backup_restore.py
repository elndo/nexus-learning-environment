"""Integration & security tests for Phase 7B: Backup/Restore, SHA-256 verification, ZipSlip, and Admin RBAC."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    backups_dir = tmp_path / "backups"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p7b.db"))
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
        yield tc, backups_dir


def _register(tc: TestClient, username: str, email: str) -> str:
    csrf = tc.get("/api/auth/csrf").json()["csrf_token"]
    r = tc.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email,
            "display_name": username,
            "password": "BackupAdminPassword!1",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert r.status_code == 201
    return r.json()["csrf_token"]


def test_backup_verify_preview_and_restore_to_copy(client):
    tc, backups_dir = client
    csrf_admin = _register(tc, "backup_admin", "bkadmin@nexus.local")

    # Create a learner note before backup
    note_before = tc.put(
        "/api/learning/notes/lesson/osi-tcpip-encapsulation",
        json={"content_markdown": "BEFORE BACKUP NOTE"},
        headers={"X-CSRF-Token": csrf_admin},
    )
    assert note_before.status_code == 200

    # Create backup
    bk = tc.post("/api/backups", json={"include_evidence": True}, headers={"X-CSRF-Token": csrf_admin})
    assert bk.status_code == 201
    fname = bk.json()["filename"]
    assert (backups_dir / fname).is_file()

    # Verify backup
    ver = tc.post(f"/api/backups/{fname}/verify", headers={"X-CSRF-Token": csrf_admin})
    assert ver.status_code == 200
    assert ver.json()["integrity_ok"] is True

    # Download backup safely
    dl = tc.get(f"/api/backups/{fname}/download")
    assert dl.status_code == 200
    assert "attachment" in dl.headers["content-disposition"]
    assert dl.headers["x-content-type-options"] == "nosniff"

    # Mutate note AFTER backup
    tc.put(
        "/api/learning/notes/lesson/osi-tcpip-encapsulation",
        json={"content_markdown": "MUTATED AFTER BACKUP"},
        headers={"X-CSRF-Token": csrf_admin},
    )

    # Preview restore
    prev = tc.post(
        "/api/backups/restore/preview",
        json={"filename": fname},
        headers={"X-CSRF-Token": csrf_admin},
    )
    assert prev.status_code == 200
    assert prev.json()["integrity_ok"] is True

    # Restore without confirm_overwrite MUST fail (400)
    no_conf = tc.post(
        "/api/backups/restore",
        json={"filename": fname, "confirm_overwrite": False},
        headers={"X-CSRF-Token": csrf_admin},
    )
    assert no_conf.status_code == 400

    # Restore with confirm_overwrite=true restores BEFORE BACKUP NOTE
    ok = tc.post(
        "/api/backups/restore",
        json={"filename": fname, "confirm_overwrite": True},
        headers={"X-CSRF-Token": csrf_admin},
    )
    assert ok.status_code == 200
    restored_note = tc.get("/api/learning/notes/lesson/osi-tcpip-encapsulation").json()
    assert restored_note["content_markdown"] == "BEFORE BACKUP NOTE"

    # Non-admin learner is blocked (403)
    tc.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_admin})
    _register(tc, "plain_user", "plainbk@nexus.local")
    assert tc.get("/api/backups").status_code == 403


def test_zipslip_backup_rejected(client):
    tc, backups_dir = client
    csrf_admin = _register(tc, "zip_admin", "zipadmin@nexus.local")

    bad_zip = backups_dir / "evil-zipslip.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../../evil.txt", "pwn")
        zf.writestr("manifest.json", "{}")
        zf.writestr("nexus.db", "fake")

    res = tc.post("/api/backups/evil-zipslip.zip/verify", headers={"X-CSRF-Token": csrf_admin})
    assert res.status_code == 400
