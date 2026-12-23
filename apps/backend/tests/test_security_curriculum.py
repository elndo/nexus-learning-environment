"""OWASP and WSTG curriculum remains in the searchable learning catalog."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    data = tmp_path / "data"
    monkeypatch.setenv("NEXUS_DATA_DIR", str(data))
    monkeypatch.setenv("NEXUS_DB_PATH", str(data / "curriculum.db"))
    monkeypatch.setenv("NEXUS_SECURE_COOKIES", "false")
    from app.db.session import get_sessionmaker
    from app.main import create_app
    from app.seed import seed_all

    app = create_app()
    with TestClient(app) as tc:
        with get_sessionmaker()() as db:
            first = seed_all(db)
            second = seed_all(db)
            assert first["lessons"] == second["lessons"]
        yield tc


def test_top10_and_wstg_lessons_are_complete_searchable_and_linked(client: TestClient):
    course = client.get("/api/courses/cybersecurity-foundations")
    assert course.status_code == 200
    lessons = [lesson for module in course.json()["modules"] for lesson in module["lessons"]]
    slugs = {lesson["slug"] for lesson in lessons}
    assert {f"owasp-2025-a{i:02}" for i in range(1, 11)} | {"owasp-wstg-v42-checklist"} <= slugs

    detail = client.get("/api/lessons/owasp-2025-a03")
    assert detail.status_code == 200
    body = detail.json()
    assert body["objectives"] and body["prerequisites"] and body["sections"]
    assert body["knowledge_check"] and body["practice_prompt"]
    assert any("top10.owasp.org/2025" in ref["url"] and ref["version"] == "OWASP Top 10:2025" for ref in body["references"])
    search = client.get("/api/search", params={"q": "Mishandling Exceptional Conditions"})
    assert search.status_code == 200
    assert any(item["entity_id"] == "owasp-2025-a10" for item in search.json()["results"])
    questions = {item["code"] for item in client.get("/api/questions").json()}
    assert {"Q-OWASP-A01", "Q-OWASP-A05", "Q-OWASP-A07", "Q-OWASP-A09", "Q-WSTG-SCOPE"}.issubset(questions)
    assert client.get("/api/exams").json()[0]["question_count"] >= 9

    wstg = client.get("/api/lessons/owasp-wstg-v42-checklist").json()
    paragraphs = " ".join(p for section in wstg["sections"] for p in section["paragraphs"])
    for category in ("INFO", "CONF", "IDENT", "ATHN", "ATHZ", "SESS", "INPV", "ERRH", "CRYP", "BUSL", "CLNT", "APIT"):
        assert category in paragraphs
    assert any("wstg.owasp.org/v4.2" in ref["url"] for ref in wstg["references"])


def test_curriculum_lesson_completion_persists_for_authenticated_learner(client: TestClient):
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    registered = client.post("/api/auth/register", json={"username": "web_learner", "email": "web@nexus.local", "display_name": "Web Learner", "password": "StrongTestPassword!123"}, headers={"X-CSRF-Token": token})
    assert registered.status_code == 201
    result = client.put("/api/learning/lessons/owasp-2025-a01/progress", json={"status": "completed", "percent_complete": 100}, headers={"X-CSRF-Token": registered.json()["csrf_token"]})
    assert result.status_code == 200
    assert result.json()["status"] == "completed"
    assert client.get("/api/dashboard/summary").json()["completed_lessons"] == 1
