# CHANGELOG — NEXUS

Semua perubahan signifikan per fase dicatat di file ini.

## [0.7.0-alpha.4] - 2026-12-29 (Phase 7 — Final QA)
### Added
- Lazy-loaded frontend routes, Playwright Chromium smoke tests for page navigation and mobile keyboard behavior, and mobile drawer focus management.

### Verified
- Backend 47/47; frontend Vitest 15/15, typecheck, lint, and production build passed.
- Playwright Chromium E2E passed 2/2; manual contributor review reported no visible desktop/mobile issues.
- `npm audit --json` reported 0 vulnerabilities across 378 dependencies.

## [0.7.0-alpha.3] - 2026-12-29 (Phase 7C — Integration QA)
### Added
- End-to-end API test for the local learner journey across learning, exam, lab evidence, career simulation, Skill Matrix, portfolio, backup/restore, and offline packs.
- Local installation and usage guide plus a release-readiness report that records verified checks and remaining QA gates.

### Verified
- Focused Phase 7C journey test passed 1/1 in the contributor environment.
- Full backend suite passed 47/47 with no warnings after restoring the missing synthetic SOC log fixture and parsing syslog dates with an explicit year.
- Frontend Vitest passed 14/14; typecheck, ESLint, and production build passed after restoring ignored mock preview data.
- Backend `compileall`, empty-database Alembic upgrade, and `alembic check` passed in the QA workspace.
- `npm audit --json` reported 0 vulnerabilities across 378 resolved dependencies.

### Remaining
- Final release checkpoint.

## [0.7.0-alpha.2] - 2026-12-29 (Phase 7B — Backup, Restore & LAN Opt-In)
### Added
- Endpoint admin-only `app/api/routes/backups.py` untuk backup `.zip` konsisten (`sqlite3.Connection.backup`), `manifest.json` SHA-256, verifikasi integritas (`PRAGMA integrity_check`), proteksi ZipSlip, preview restore, dan restore dengan `confirm_overwrite=true` + salinan pra-restore otomatis.
- UI Backup & Restore (khusus Administrator) di `SettingsPage.tsx`.
- Dokumentasi `docs/guides/LAN_HTTPS_AND_FIREWALL.md` serta launcher opt-in `scripts/start-lan-optin.ps1`.
- Integration & security tests `tests/test_phase7b_backup_restore.py`.

## [0.7.0-alpha.1] - 2026-12-29 (Phase 7A — PWA & Explicit Offline Lesson Packs)
### Added
- Endpoint `app/api/routes/offline.py` (`GET /api/offline/packs` dan `GET /api/offline/packs/{pack_id}`) untuk bundel materi non-PII berversi.
- PWA `manifest.webmanifest`, `nexus-icon.svg`, dan Service Worker berversi (`public/sw.js` dengan `nexus-shell-v1` & `nexus-packs-v1`, mengecualikan endpoint auth/pribadi/admin).
- Manager `src/lib/offlinePacks.ts`, fallback offline pada `LessonReaderPage.tsx`, UI pengelola pack di `SettingsPage.tsx`, indikator online/offline & update banner di `AppShell.tsx`, serta pembersihan cache saat logout.
- Tests `tests/test_phase7a_offline.py` dan `src/lib/offlinePacks.test.ts`.

## [0.6.0] - 2026-12-29 (Phase 6D — Safe Artifact Importers, Content Admin & GNS3 Eval)
### Added
- Parser aman `app/api/routes/imports.py` (`POST /api/imports/pcap` untuk metadata PCAP/PCAPNG dengan magic bytes & batas 5 MB / 50.000 paket; `POST /api/imports/nmap-xml` memakai `defusedxml` untuk memblokir XXE/DTD dengan batas 2 MB) dan riwayat terisolasi per pengguna.
- Komponen `ArtifactImporterCard.tsx` pada Lab Center.
- Endpoint `GET /api/admin/content/{entity_type}/{entity_id}/versions` serta integrasi penuh `AdminPage.tsx` (transisi lifecycle, riwayat versi, metadata media/lisensi, dan audit log dengan RBAC backend) + `AdminPage.test.tsx`.
- Evaluasi jujur GNS3 API di `docs/architecture/gns3-evaluation.md` (tidak aktif karena server GNS3 tidak terpasang di host).
- Integration & security tests `tests/test_phase6d_imports_admin.py`.

## [0.6.0-alpha.3] - 2026-12-29 (Phase 6C — Skill Matrix, Recommendations & Portfolio)
### Added
- Memperluas `GET /api/learning/skills/matrix` untuk menyertakan `career_ticket` bersama `exam_objective` dan `lab_rubric` (tanpa skor sintetis dari pembukaan/penyelesaian lesson), histori skor per skill, serta rekomendasi `lessons`, `labs`, dan `tickets` penutup gap dari database.
- Menambahkan `GET /api/learning/skills/portfolio` untuk ekspor portofolio JSON per pengguna dengan `Content-Disposition: attachment` dan `X-Content-Type-Options: nosniff`.
- Memperbarui `SkillsPage.tsx` dengan ringkasan domain, histori evidence, tautan rekomendasi penutup gap, dan tombol ekspor portofolio; menambahkan `tests/test_phase6c_skills.py` dan memperbarui `SkillsPage.test.tsx`.

## [0.6.0-alpha.2] - 2026-12-25 (Phase 6B — SOC Analyst & System Administrator Simulation)
### Added
- Skenario tiket `SOC-2110` (`SOC Analyst`) dan `SYS-3042` (`System Administrator`) di `seed.py`.
- Model `CareerAttemptEvidence` dan migrasi aditif Alembic `6b1000000001_add_career_attempt_evidence.py`.
- Endpoint `/api/career/evidence-options` dan `POST /api/career/tickets/{ticket_code}/evidence-link` dengan validasi kepemilikan ketat (SOC triage, incident, dan lab evidence milik pengguna) serta UI penautan evidence di `CareerPage.tsx`.
- Integration test `tests/test_phase6b_soc_sysadmin.py` untuk alur SOC/SysAdmin, evidence linking, dan penolakan cross-user hijacking.

## [0.6.0-alpha.1] - 2026-12-25 (Phase 6A — Career Simulation: NOC & Network Engineer)
### Fixed & Added
- Memperbaiki implementasi awal `app/api/routes/career.py` (import `get_db`, `get_optional_user`, proteksi `verify_csrf`, audit log, pemetaan `Skill.slug` ke slug aktual `ipv4-subnetting`/`vlan-switching`/`linux-ops`/`soc-triage`, dan penghapusan duplikat import di `main.py`).
- Menambahkan endpoint `GET /api/career/history` serta pemisahan dimensi skor heuristik beserta `limitation_note` eksplisit bahwa skor otomatis bersifat formatif dan bukan bukti kompetensi operasional terverifikasi.
- Menghubungkan `CareerPage.tsx` ke API `/api/career/*` (filter peran, checklist investigasi, simpan draft, kirim resolusi, hasil heuristik, dan riwayat simulasi).
- Menambahkan `tests/test_phase6a_career.py` dan `src/pages/CareerPage.test.tsx`; memperbaiki asumsi urutan tanggal pada `tests/test_incident_response.py`.

## [0.5.2] - 2026-12-23 (Phase 5 — Incident Response workflow)
### Added
- Additive Alembic revision `43eace1a1f62` creates incidents, transition history, stage checklist, timeline, evidence, analyst notes, rubric assessments, and report snapshots.
- User-scoped API creates incidents from owned saved SOC triage, snapshots source alert/evidence, records seven-stage forward/skip/exception transitions, owner-scoped evidence links, rubric, close state, and versioned JSON report export.
- Incident dashboard/detail workspace uses API persistence for alert, severity/priority, stage progress, checklist claims, timeline, evidence, notes/findings, transitions, assessment, and report.
- Explicit analyst execution labels distinguish performed, simulated, recommended, and not applicable. Report states NEXUS does not independently verify operational execution.
- Backend integration tests for CSRF, isolation, data across restart, checklist/stage validation, evidence, timeline order, and report; frontend interaction test for incident creation from saved triage.

### Verified
- Backend 21/21; frontend Vitest 8/8; lint/typecheck/build; migration from empty DB; `alembic check` without drift.

### Remaining
- Phase 5 OWASP/WSTG curriculum, safe log import, full security labs, and manual responsive/browser QA remain open; Phase 6/7 not started.

## [0.5.1] - 2026-12-23 (Phase 5 — Persisted SOC triage)
### Added
- Local synthetic dataset and auth-log timeline API with searchable event kinds and explainable SSH authentication burst severity.
- Possible MITRE ATT&CK T1110 mapping with reference URL, source version/date, and explicit uncertainty language.
- Additive `security_triages` migration, CSRF-protected user-scoped save/history/detail endpoints, evidence and alert snapshots, analyst/MITRE assessment, notes, scope acknowledgment, and audit log entry.
- Cybersecurity UI now consumes the backend dataset and allows authenticated analysts to save and reopen triage history; offline preview remains read-only.

### Verified
- Backend 14/14; frontend Vitest 7/7; frontend typecheck, lint and production build passed; migration applied to a throwaway empty SQLite DB.

### Remaining
- Incident response lifecycle, import/export, broad security curriculum/labs, Phase 6/7, dependency audit, and full final QA remain open.

## [0.4.0] - 2026-12-22 (Phase 4 — Virtual Lab Center)
### Added
- Lab catalog/detail Phase 4 dengan 10 seeded labs, device/IP tables, prerequisites, steps, expected states, troubleshooting, reset guidance, safety boundaries, checklist, dan rubric.
- React Flow conceptual topology schematic berbasis IP table per lab; halaman Labs dimuat secara lazy untuk membatasi ukuran initial bundle.
- IPv4 CIDR calculator dan VLSM largest-first allocation dengan validasi kapasitas.
- Download template/dataset allowlist dan evidence API dengan CSRF, safety gate, extension/magic-byte validation, bounded file/request size, UUID storage names, canonical-path validation, owner/admin access, attachment disposition, dan `nosniff`.
- Backend tests untuk Phase 4 API/security dan frontend test support untuk `ResizeObserver`/lazy route.

### Verified
- Backend Pytest 11/11; frontend typecheck/lint; Vitest 4/4; production build; Alembic upgrade dari DB kosong.
- Detail pengujian dan batasan dicatat di `TEST_REPORT.md`.

## [0.5.0] - 2026-12-22 (Phase 5 — Initial Cybersecurity Vertical Slice)
### Added
- Synthetic auth.log parser with defensive classification for failed/invalid and accepted SSH events.
- Local Blue Team triage view with event counts, frequent source summary, text/type filters, explicit scope acknowledgment, and a session-only review state.
- Unit and UI tests for event parsing, malformed-line visibility, filters, counts, and the safety gate.

### Status
- Phase 5 remains in progress; incident workflow, SIEM alert reasoning, persisted evidence, curriculum, and isolated Red Team labs remain open.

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

## [0.5.3] - 2026-12-23 (Phase 5 — Safe Log Import)
### Added
- User-scoped bounded log preview/import/history/detail/export for RFC3164-style auth/syslog and NEXUS JSONL, with safe UUID storage and checksum validation.
- Imported datasets feed the existing persistent SOC triage flow; upload UI previews and reopens backend datasets.
- Additive migration `39d6d866c350`.
- Parser, API security, persistence, migration and frontend workflow coverage.

### Verified
- Backend 32/32, frontend Vitest 9/9, lint/typecheck/build, empty-database migration and Alembic drift check passed.

### Remaining
- OWASP/WSTG curriculum and completed Security Lab integration/QA remain open.

## [0.5.4] - 2026-12-23 (Phase 5 — OWASP/WSTG Curriculum)
### Added
- Ten original OWASP Top 10:2025 learning lessons and an OWASP WSTG v4.2 checklist lesson seeded idempotently into the existing Cybersecurity course.
- Lessons are searchable/readable via catalog APIs, linked via the existing cybersecurity learning paths, and use existing user-scoped progress; formative knowledge checks/rubrics and official source/version metadata included.
- Source registries and verification date documented under `docs/security/`.

### Verified
- Backend 34/34, frontend 9/9, typecheck/lint/build, and curriculum-specific search/progress/idempotence tests passed.

### Remaining
- Security lab component coverage, assessment persistence and Skill Matrix integration remain open.

## [0.5.5] - 2026-12-23 (Phase 5 — Cybersecurity Center complete)
### Added
- 21 scoped security labs with complete objectives, starting scenarios, expected outcomes, evidence and verification requirements, cleanup, rubric, and references. Added synthetic Nmap XML, PCAP, and web case fixtures.
- Additive lab metadata migration `a146bf80dc3a`; completion now requires a score for every rubric criterion and feeds user-scoped Skill Matrix evidence.
- Skill Matrix API/UI uses scored exam objective and lab rubric records; lesson completion no longer creates a synthetic skill score.
- OWASP/WSTG questions added to the Question Bank and existing exam.
- Upgraded Vitest/jsdom/React Router to patched compatible majors; added `httpx2` for Starlette TestClient.
- Phase 5 source registries, safe import/lab docs, and security audit report.

### Verified
- Backend 37/37, frontend 11/11, typecheck/lint/production build, empty DB migration/Alembic check, and npm audit 0 vulnerabilities.

### Limitations
- Manual/Playwright responsive QA, backend static lint/type tooling, and a live intentionally vulnerable web target remain outside this milestone; see `TEST_REPORT.md` and security audit report.
