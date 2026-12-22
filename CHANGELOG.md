# CHANGELOG — NEXUS

Semua perubahan signifikan per fase dicatat di file ini.

## [0.3.0] - 2026-12-22 (Phase 3 — Learning & Assessment Engine)
### Added
- API personal learning (`learning.py`) untuk progress, catatan, dan bookmark per pengguna.
- API assessment (`assessment.py`) dengan question bank, timed exam attempts, **immutable `snapshot_json`**, grading, history, dan analitik objective.
- Verifikasi dan pemisahan blueprint Cisco CCNA 200-301 v1.1 (last test 2027-02-02) dan v2.0 (first test 2027-02-03).
- Integrasi frontend penuh untuk `CoursesPage` (dengan FTS5 global search), `LessonReaderPage`, `ExamsPage`, `CertificationsPage`, dan `ResourcesPage`.
- Integration tests Pytest (`test_phase3_learning_assessment.py`).

## [0.2.0] - 2026-12-22 (Phase 2 — Backend & Database)
### Added
- Backend FastAPI + SQLAlchemy 2.x + Pydantic v2 + SQLite FTS5 + Alembic di `apps/backend/`.
- Migrasi awal Alembic (`b0b908598ce7_initial_nexus_schema.py`).
- Keamanan backend: Argon2 password hashing, opaque server-side sessions (`HttpOnly`, `SameSite=Lax`), double-submit CSRF token validation, sliding-window rate limiter, backend RBAC (`learner`, `editor`, `admin`), audit logs, masked PII email, security headers, strict localhost CORS.
- Seed idempoten bebas password hardcoded (`app/seed.py`).
- Integrasi frontend (`src/lib/api.ts`, `AuthContext.tsx`, `LoginPage.tsx`, `AppShell.tsx`, `DashboardPage.tsx`) dan launcher `scripts/start-dev.ps1`.
- Integration tests Pytest (`tests/test_phase2_api.py`).

## [0.1.0] - 2026-12-22 (Phase 1 — Frontend Foundation)
### Added
- Aplikasi frontend React 18 + TypeScript + Vite 6 + Tailwind CSS 3 + React Router di `apps/frontend/`.
- Design system dark-first (charcoal/navy + blue/cyan), komponen UI aksesibel (`Card`, `Badge`, `StatusBadge`, `Button`, `ProgressBar`, `MockDataBanner`, `CodeBlock`, `Modal`).
- Diagram SVG orisinal konseptual (`TopologySvg.tsx`) untuk OSI/TCP-IP encapsulation, VLAN trunking 802.1Q, dan Isolated Learning Lab.
- 13 halaman fungsional berlabel `Representative Mock Data` (Dashboard, Learning Paths, Courses, Lesson Reader, Labs, Exams, Cybersecurity, Career Simulation, Skill Matrix, Certifications, Resources, Admin, Settings).
- Unit test Vitest + React Testing Library (`src/App.test.tsx`).

### Fixed
- Pemisahan `vitest.config.ts` dari `vite.config.ts` untuk menghindari konflik tipe plugin antara Vite 6 dan Vitest 2.
- Penambahan React Router v7 future flags untuk menghilangkan peringatan konsol.

## [0.0.0] - 2026-12-22 (Phase 0 — Foundation)
### Added
- Audit environment Windows 11, Git, Node.js, npm, Python, SQLite FTS5, disk, browser, dan lab tools.
- Inisialisasi repository Git dan `.gitignore` untuk melindungi data runtime, secrets, backups, dan dependency caches.
- Struktur direktori baseline (`docs/`, `references/`, `assets/`, `apps/`, `data/`, `tests/`, `scripts/`, `backups/`).
- Salinan Markdown terstruktur spesifikasi utama di `docs/MASTER_PROJECT_SPECIFICATION.md` (menjaga file `.docx` asli tetap utuh di root).
- ADR-001 hingga ADR-005 untuk layout workspace, mitigasi Node/npm `OPENSSL_CONF`, arsitektur SQLite FTS5, strategi autentikasi/RBAC/keamanan, dan akses LAN/HTTPS PWA.
- Draft arsitektur sistem dan skema database (`docs/architecture/`).
- Kebijakan asset/lisensi dan standar konten/lab/soal (`docs/content-guidelines/`).
- `references/source-registry.csv` dan `references/licenses/README.md`.
- Skrip pemeriksaan environment `scripts/check-env.ps1`.
- File pelacakan proyek: `README.md`, `PROJECT_STATUS.md`, `TASK_BACKLOG.md`, `CHANGELOG.md`, `NEXT_SESSION.md`, `TEST_REPORT.md`.
