"""Integration tests for Phase 2 backend: health, auth cookie+CSRF, RBAC, audit, catalog, and FTS5."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    db_path = data_dir / "test_nexus.db"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(db_path))
    monkeypatch.setenv("NEXUS_BACKUPS_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("NEXUS_SECURE_COOKIES", "false")

    from app.core.security import rate_limiter

    rate_limiter.reset()

    from app.main import create_app
    from app.db.session import get_sessionmaker
    from app.seed import seed_all

    app = create_app()
    with TestClient(app) as tc:
        with get_sessionmaker()() as db:
            seed_all(db)
        yield tc


def _get_csrf(tc: TestClient) -> str:
    r = tc.get("/api/auth/csrf")
    assert r.status_code == 200
    return r.json()["csrf_token"]


def _register(tc: TestClient, username: str, email: str, password: str, display_name: str = "User Test"):
    csrf = _get_csrf(tc)
    return tc.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": email,
            "display_name": display_name,
            "password": password,
        },
        headers={"X-CSRF-Token": csrf},
    )


def test_health_and_security_headers(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["bind_mode"] == "localhost_only"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Cache-Control"] == "no-store"


def test_csrf_enforced_on_state_changing_endpoints(client: TestClient):
    r = client.post(
        "/api/auth/login",
        json={"username": "nobody", "password": "a-very-strong-password"},
    )
    assert r.status_code == 403


def test_auth_bootstrap_admin_rbac_and_logout(client: TestClient):
    assert client.get("/api/auth/bootstrap-status").json()["needs_setup"] is True

    # First user becomes admin
    r1 = _register(client, "admin1", "admin1@nexus.local", "StrongPassphrase!1", "Admin Satu")
    assert r1.status_code == 201
    admin_data = r1.json()
    assert "admin" in admin_data["user"]["roles"]
    assert admin_data["user"]["email"] == "ad***@nexus.local"  # masked PII

    # Admin can access audit logs
    assert client.get("/api/admin/audit-logs").status_code == 200

    # Logout revokes session
    csrf = admin_data["csrf_token"]
    assert client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Second user is learner only and cannot access admin routes
    r2 = _register(client, "learner1", "learner1@nexus.local", "AnotherStrongPass!2", "Learner Satu")
    assert r2.status_code == 201
    assert r2.json()["user"]["roles"] == ["learner"]
    assert client.get("/api/admin/audit-logs").status_code == 403
    assert client.get("/api/admin/content-summary").status_code == 403
    assert client.get("/api/admin/users").status_code == 403


def test_catalog_and_fts5_search(client: TestClient):
    summary = client.get("/api/dashboard/summary").json()
    assert summary["courses_count"] >= 4
    assert summary["lessons_count"] >= 4
    assert summary["labs_count"] >= 3

    paths = client.get("/api/paths").json()
    assert len(paths) == 4

    lesson = client.get("/api/lessons/osi-tcpip-encapsulation").json()
    assert lesson["diagram_kind"] == "osi-encapsulation"
    assert len(lesson["glossary"]) >= 3

    search = client.get("/api/search?q=encapsulation").json()
    assert any(item["entity_id"] == "osi-tcpip-encapsulation" for item in search["results"])

    # SQL injection attempt in search query safely returns empty/no crash
    sqli = client.get("/api/search?q=' OR 1=1; --")
    assert sqli.status_code == 200
