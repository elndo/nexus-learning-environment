# NEXT SESSION — NEXUS

**Checkpoint terakhir:** Phase 2 — Backend & Database selesai (2026-12-22).

## Cara Melanjutkan Tanpa Mengulang Analisis

1. Baca ringkasan status di [PROJECT_STATUS.md](file:///c:/Users/nando/NEXUS/PROJECT_STATUS.md) dan daftar tugas di [TASK_BACKLOG.md](file:///c:/Users/nando/NEXUS/TASK_BACKLOG.md).
2. Backend (`apps/backend/.venv`, Alembic `b0b908598ce7`, seed idempoten, Pytest 4/4) dan Frontend (`apps/frontend`, Vitest 4/4, Vite build) sudah lulus.
3. **Catatan penting Windows Sandbox:** `pytest` dengan FastAPI `TestClient` memanggil `socket.socketpair()` yang menggantung di sandbox; jalankan `pytest` di luar sandbox.
4. **Langkah berikutnya (Phase 3 — Learning & Assessment Engine):**
   - Tambahkan API learning progress, notes, bookmarks (`app/api/routes/learning.py`).
   - Tambahkan API Question Bank, Timed Exam start (immutable snapshot JSON), save answer/flag, submit/score, history & analytics (`app/api/routes/assessment.py`).
   - Hubungkan `CoursesPage`, `LessonReaderPage`, `PathsPage`, `CertificationsPage`, `ResourcesPage`, dan `ExamsPage` ke backend API nyata + halaman Global Search FTS5.
   - Uji snapshot immutability (edit soal setelah ujian dimulai tidak mengubah hasil/isi attempt historis).

## Batasan yang Harus Tetap Dipatuhi
- Eksekusi sekuensial (1 build/test per waktu; RAM baseline 8 GB).
- Tidak memakai Docker Desktop, tidak mengubah env global Windows tanpa izin.
- Selalu ikuti `mandatory-secure-web-skills`: no `localStorage`/`sessionStorage` untuk auth token, no `dangerouslySetInnerHTML` tanpa `DOMPurify`, no `alert/confirm/prompt`, bind server testing ke `127.0.0.1` / `localhost`.
