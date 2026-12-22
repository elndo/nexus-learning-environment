# NEXT SESSION — NEXUS

**Checkpoint terakhir:** Phase 1 — Frontend Foundation selesai (2026-12-22).

## Cara Melanjutkan Tanpa Mengulang Analisis

1. Baca ringkasan status di [PROJECT_STATUS.md](file:///c:/Users/nando/NEXUS/PROJECT_STATUS.md) dan daftar tugas di [TASK_BACKLOG.md](file:///c:/Users/nando/NEXUS/TASK_BACKLOG.md).
2. `apps/frontend/` telah lolos `typecheck`, `lint`, `vitest` (4/4), dan `vite build` (`dist 0.29 MB`).
3. **Langkah berikutnya (Phase 2 — Backend & Database):**
   - Buat Python virtual environment `apps/backend/.venv`.
   - Install FastAPI, Uvicorn, SQLAlchemy 2.x, Pydantic v2, Alembic, `pwdlib[argon2]` (atau `argon2-cffi`), `python-multipart`, `pytest`, `httpx`.
   - Implementasikan seluruh domain model SQLAlchemy + FTS5 + Alembic initial migration + auth cookie `HttpOnly` + CSRF token + RBAC (`learner`, `editor`, `admin`) + rate limiting + audit log.
   - Hubungkan frontend ke API backend (auth flow, profile, dashboard summary nyata).

## Batasan yang Harus Tetap Dipatuhi
- Eksekusi sekuensial (1 build/test per waktu; RAM baseline 8 GB).
- Tidak memakai Docker Desktop, tidak mengubah env global Windows tanpa izin.
- Selalu ikuti `mandatory-secure-web-skills`: no `localStorage`/`sessionStorage` untuk auth token, no `dangerouslySetInnerHTML` tanpa `DOMPurify`, no `alert/confirm/prompt`, bind server testing ke `127.0.0.1` / `localhost`.
