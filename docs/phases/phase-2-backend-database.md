# Phase 2 — Backend & Database Summary

- **Tanggal:** 2026-12-22
- **Status:** DONE
- **Stack:** FastAPI `0.168.4`, SQLAlchemy `2.1.10`, Pydantic `2.14.4`, Alembic `1.20.1`, SQLite `3.45.3` + FTS5, Argon2 (`argon2-cffi 25.1.0`), Pytest `8.4.2`, HTTPX `0.29.0`.
- **Deliverables:**
  - Model ORM SQLAlchemy lengkap seluruh domain (`app/db/models.py`).
  - Migrasi Alembic awal (`b0b908598ce7_initial_nexus_schema.py`) teruji dari DB kosong.
  - Seed idempoten tanpa password hardcoded (`app/seed.py`): 4 paths, 4 courses, 4 lessons, 5 original questions, 3 labs, 4 career tickets, 29 source references, 49 FTS5 indexed items.
  - Auth server-side opaque session (`HttpOnly`, `SameSite=Lax`, prefix `__Host-` + `Secure` saat HTTPS), Double-Submit CSRF token, Argon2 password hashing, rate limiting, PII email masking, audit logs, security headers, strict CORS localhost.
  - Frontend API client (`src/lib/api.ts`), `AuthContext`, `LoginPage`, dan integrasi live summary di `DashboardPage`.
  - Script dev lokal: `scripts/start-dev.ps1`.
- **Ukuran:** `apps/backend/.venv` `72.4 MB`, `data/` `0.66 MB`.
- **Hasil uji:** Alembic upgrade PASS, Double seed idempotency PASS, Pytest 4/4 PASS (`5.20s`), Frontend typecheck/lint/vitest (4/4)/build PASS.
- **Catatan lingkungan:** Di Windows sandbox, `socket.socketpair()` menggantung sehingga `pytest` TestClient dijalankan di luar sandbox.
