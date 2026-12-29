"""Tests for Phase 7A explicit, PII-free offline lesson packs."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data_dir = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data_dir))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data_dir / "test_p7a.db"))
    monkeypatch.setenv("NEXUS_SECURE_COOKIES", "false")

    from app.db.session import get_sessionmaker
    from app.main import create_app
    from app.seed import seed_all

    app = create_app()
    with TestClient(app) as tc:
        with get_sessionmaker()() as db:
            seed_all(db)
        yield tc


def test_offline_packs_list_and_pii_free_bundle(client: TestClient):
    packs = client.get("/api/offline/packs")
    assert packs.status_code == 200
    rows = packs.json()
    assert len(rows) >= 4
    first = rows[0]
    assert first["lesson_count"] >= 1
    assert first["approx_bytes"] > 0

    bundle = client.get(f"/api/offline/packs/{first['pack_id']}")
    assert bundle.status_code == 200
    data = bundle.json()
    assert data["contains_user_data"] is False
    assert data["schema_version"] == "1.0"
    assert len(data["lessons"]) >= 1
    assert "sections" in data["lessons"][0]

    assert client.get("/api/offline/packs/non-existent-pack").status_code == 404
