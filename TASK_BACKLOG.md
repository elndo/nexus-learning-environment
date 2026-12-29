# TASK BACKLOG — NEXUS

Legenda: `[x]` Selesai • `[~]` Berjalan • `[ ]` Belum mulai • `[!]` Butuh keputusan/input

## Phase 0 — Foundation
- [x] Baca seluruh 19 halaman `NEXUS_Master_Project_Specification_for_Antigravity.docx`
- [x] Audit environment Windows (Git, Node, npm, Python, SQLite FTS5, disk, browser, lab tools)
- [x] Inisialisasi Git repository dan `.gitignore`
- [x] Buat struktur folder proyek (`docs/`, `references/`, `assets/`, `apps/`, `data/`, `tests/`, `scripts/`, `backups/`)
- [x] Buat `README.md`, `PROJECT_STATUS.md`, `TASK_BACKLOG.md`, `CHANGELOG.md`, `NEXT_SESSION.md`, `TEST_REPORT.md`
- [x] Buat salinan terstruktur `docs/MASTER_PROJECT_SPECIFICATION.md`
- [x] Buat ADR-001 s.d. ADR-005
- [x] Buat `docs/architecture/overview.md` dan `docs/architecture/database-schema-draft.md`
- [x] Buat `docs/content-guidelines/asset-and-licensing-policy.md` dan `content-standards.md`
- [x] Buat `references/source-registry.csv` dan `references/licenses/README.md`
- [x] Buat dan jalankan `scripts/check-env.ps1`
- [x] Buat Git checkpoint commit Phase 0

## Phase 1 — Frontend Foundation
- [x] Periksa kompatibilitas dependensi (`scan_dependencies` sidecar tidak aktif, dicatat)
- [x] Setup `apps/frontend` (React + TypeScript + Vite + Tailwind CSS + React Router + Lucide)
- [x] Buat helper script Windows (`scripts/npm-nexus.cmd`: `npm.cmd` + clear `OPENSSL_CONF` per-process)
- [x] Implementasikan design system dark-first (charcoal/navy + blue/cyan, accessible focus/contrast)
- [x] Implementasikan responsive shell (desktop sidebar, breadcrumb, global search bar, mobile drawer/nav)
- [x] Implementasikan semua halaman utama dengan label eksplisit `Representative Mock Data`: Dashboard, Learning Paths, Courses, Lesson Reader, Lab Center, Exam Interface, Career Simulation, Skill Matrix, Resource Library, Content Admin, Backup & Settings
- [x] Jalankan typecheck, lint, Vitest unit tests, production build (`vite build`)
- [x] Checkpoint Git Phase 1 & perbarui dokumen status

## Phase 2 — Backend & Database
- [x] Setup `apps/backend/.venv` dengan FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, argon2-cffi, defusedxml, Pytest, httpx
- [x] Implementasikan schema model SQLAlchemy seluruh domain + FTS5 table
- [x] Konfigurasi Alembic & uji migration dari DB kosong (`b0b908598ce7`)
- [x] Implementasikan autentikasi (`HttpOnly`, `SameSite=Lax` cookie session + CSRF double-submit token) & rate limiting
- [x] Implementasikan backend RBAC (`learner`, `editor`, `admin`) & audit log
- [x] Implementasikan security headers, strict CORS localhost, error handler generik
- [x] Implementasikan seed idempoten tanpa hardcoded password & API endpoints awal
- [x] Hubungkan frontend ke API backend (auth flow, login/bootstrap page, live dashboard summary)
- [x] Jalankan Pytest unit + integration tests, frontend build & test
- [x] Checkpoint Git Phase 2

## Phase 3 — Learning & Assessment Engine
- [x] Verifikasi blueprint sertifikasi CCNA v1.1/v2.0 (last/first date Feb 2/3, 2027 dari Cisco Learning Network)
- [x] Implementasikan CRUD/read & repository untuk Learning Paths, Courses, Modules, Lessons, Resources
- [x] Seed konten orisinal berkualitas (Indonesia + technical English) beserta diagram SVG orisinal
- [x] Implementasikan FTS5 global search API & UI
- [x] Implementasikan learning progress, notes, dan bookmarks (user-scoped)
- [x] Implementasikan Question Bank (soal original + alasan opsi salah + objective mapping)
- [x] Implementasikan Timed Exam Engine dengan immutable attempt snapshots, flag/review, scoring, history, dan analitik per objective
- [x] Uji konsistensi snapshot ujian (answer key dimutasi setelah start) & isolasi antar user
- [x] Checkpoint Git Phase 3

## Phase 4 — Virtual Lab Center
- [x] Implementasikan Lab catalog, detail view, topology viewer React Flow (schematic konseptual), prerequisites, IP table, steps, expected output, troubleshooting, reset/cleanup, safety note.
- [x] Seed lab awal: subnetting/VLSM, VLAN/STP, static/OSPF, DHCP/DNS/NAT, Linux SSH/firewall, Wireshark, Nmap authorized subnet; ditambah SOC dan web security seed awal.
- [x] Buat lab config/dataset templates terpilih dan interactive IPv4/CIDR + VLSM calculator.
- [x] Implementasikan evidence upload aman (allowlist, magic bytes, ukuran request dan file, UUID filename, canonical path boundary, download `attachment` + `nosniff`, CSRF, user ownership).
- [x] Implementasikan lab completion checklist dan assessment rubric.
- [x] Uji security upload, size limit, cross-user download isolation, template allowlist/path traversal, subnet/VLSM API.
- [x] Checkpoint Git Phase 4 (commit dibuat setelah dokumentasi akhir diperbarui).

## Phase 5 — Cybersecurity Center
- [x] Audit UI/seed Cybersecurity yang ada dan verifikasi dataset lokal sintetis RFC 5737.
- [x] Buat Blue Team auth-log triage workspace: parser backend dan UI, event timeline, search/type filters, synthetic dataset lokal, defensive scope acknowledgment.
- [x] Buat explainable alert severity untuk burst SSH auth failure, dukung evidence event dan kandidat ATT&CK T1110 ber-confidence possible beserta versi/referensi.
- [x] Persist triage snapshot, assessment, notes, evidence, audit event dan riwayat user-scoped dengan CSRF dan migration additive `c71a9d32e841`.
- [x] Integrasikan UI save/reopen history dan keadaan offline/login; SOC milestone backend 14/14, frontend 7/7.
- [x] Implementasikan kurikulum Cybersecurity: Blue Team/SOC, SIEM/IR, MITRE mapping, vulnerability management, OWASP/WSTG, dan controlled local exercises.
- [x] Implementasikan incident workflow persisted/user-scoped (Detection, Triage, Investigation, Containment, Eradication, Recovery, Lessons Learned), dashboard, checklist, timeline, report dan rubric; tests backend 21/21, UI/API interaction Vitest lulus.
- [x] Hubungkan incident ke saved SOC triage/alert/evidence; enforce CSRF, owner isolation, valid forward transitions, checklist claims, skip/exception reason, dan explicit performed/simulated/recommended labels.
- [x] Uji persistence lintas restart app, incident evidence owner checks, rubric/report generation, serta migration additive dari DB kosong (`43eace1a1f62`).
- [x] Implementasikan safe log import (auth.log/RFC3164-style syslog dan NEXUS JSONL), preview, bounded parsing, history, dataset detail/export, user isolation, serta SOC triage integration; migration `39d6d866c350`.
- [x] Implementasikan OWASP Top 10:2025 + WSTG v4.2 bersumber, searchable/readable/completable; knowledge checks masuk Question Bank dan exam.
- [x] Lengkapi 21 security labs dengan scope, objectives, starting scenario, expected output, evidence, verification, cleanup, rubric, dan referensi.
- [x] Safety boundary/attestation, user-scoped saved rubric, Skill Matrix evidence, synthetic fixtures, tanpa arbitrary shell.
- [x] Uji parser/import, SOC, incident, curriculum, labs, rubric/skill isolation, migration, dan frontend integration.
- [x] Checkpoint Safe Log Import (`0c1e94f`) dan OWASP/WSTG (`c8da639`).
- [x] Final Git checkpoint Phase 5 setelah quality/security QA.

## Phase 6 — Career Simulation, Governance & Analytics
- [x] **Phase 6A:** Career Simulation NOC & Network Engineer (`career.py` API, draft/submit/history, CSRF, audit log, SkillAssessment mapping, batasan evaluasi heuristik, `CareerPage.tsx` terhubung API)
- [x] **Phase 6B:** Career Simulation untuk SOC Analyst dan System Administrator (integrasi workflow tiket, evidence, dan assessment)
- [x] **Phase 6C:** Skill Matrix berbasis assessment dan evidence, histori skor, gap kompetensi, serta rekomendasi lesson/lab/skenario
- [x] **Phase 6D:** Parser aman PCAP/PCAPNG metadata & Nmap XML (`defusedxml`), Resource Library, dan Content Administration (`Draft → In Review → Verified → Published → Deprecated`, versioning, review, RBAC)
- [x] Evaluasi & dokumentasikan status integrasi GNS3 API (`docs/architecture/gns3-evaluation.md`)
- [x] Checkpoint Git Phase 6

## Phase 7 — Integration, Offline, Backup & Final QA
- [x] **Phase 7A:** Implementasikan PWA manifest, versioned Service Worker (`sw.js`), Explicit Offline Content Packs (`/api/offline/packs`), indikator online/offline, notifikasi update SW, dan pembersihan cache saat logout
- [x] **Phase 7B:** Implementasikan Backup & Restore (`backups.py` online SQLite backup, SHA-256 manifest, ZipSlip defense, restore preview & confirmation) serta dokumentasi Local HTTPS opt-in & Windows Firewall (`docs/guides/LAN_HTTPS_AND_FIREWALL.md`, `scripts/start-lan-optin.ps1`)
- [x] **Phase 7C:** Tambahkan uji integrasi perjalanan learner lintas learning, exam, lab, career, Skill Matrix, portfolio, backup/restore, dan offline pack.
- [x] Optimasi performa frontend: lazy route code splitting; entry JS gzip turun dari 106.85 kB menjadi 68.83 kB; output `dist` 744 KB.
- [x] Perbarui Security Review Report dan verifikasi `npm audit` pada Phase 7C.
- [x] Keyboard focus mobile navigation, visual desktop/mobile, dan Playwright Chromium smoke E2E (2/2) selesai.
- [x] Siapkan panduan instalasi/penggunaan dan laporan kesiapan rilis (`docs/guides/INSTALLATION_AND_USAGE.md`, `docs/RELEASE_REPORT.md`)
- [x] Final Git checkpoint Phase 7

- [x] Add OWASP Top 10:2025 and WSTG v4.2 source-verified lessons to searchable catalog, learning path, progress, and formative checks.
- [x] Verify idempotent seed, lesson detail, FTS search, source/version metadata, and learner progress persistence.
- [x] Complete Security Lab mandatory content and integrate evidence/verified assessment with Skill Matrix.
