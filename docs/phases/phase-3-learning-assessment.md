# Phase 3 — Learning & Assessment Engine Summary

- **Tanggal:** 2026-12-22
- **Status:** DONE
- **Deliverables:**
  - Personal learning API (`app/api/routes/learning.py`): progress tracking, notes, dan bookmarks strictly scoped per user (`user.id`).
  - Assessment & Exam API (`app/api/routes/assessment.py`): question bank list (tanpa bocor answer key), timed exam attempts dengan **immutable `snapshot_json`**, answer/flag save, auto-finalize bila expired, scoring dari snapshot, objective analytics, exam history, dan pencatatan skill evidence otomatis.
  - Verifikasi jadwal transisi **Cisco CCNA 200-301** via Cisco Learning Network: `v1.1` last date to test **2027-02-02**, `v2.0` first date to test **2027-02-03** (disimpan terpisah di `seed.py` & `references/source-registry.csv`).
  - Integrasi frontend: `CoursesPage` (+ global **FTS5 search**), `LessonReaderPage` (API + persistensi progress/notes/bookmarks), `ExamsPage` (live DB snapshot mode + objective accuracy bars + history), `CertificationsPage`, `ResourcesPage`.
- **Hasil uji:** Pytest `6/6 PASS` (termasuk snapshot immutability test & cross-user isolation), Frontend `typecheck`, `lint`, `vitest` (4/4), `build` PASS (`dist/assets/index-D_0JFge0.js 288.66 kB`, gzip `86.15 kB`).
