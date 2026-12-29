# PROJECT STATUS — NEXUS

**Terakhir diperbarui:** 2026-12-29
**Fase Aktif:** Phase 7 — Integration, Offline & Final QA (Phase 7B selesai, menuju Phase 7C & Final QA)

## Ringkasan Progres Fase

| Fase | Nama | Status | Git Checkpoint | Catatan |
| --- | --- | --- | --- | --- |
| Phase 0 | Foundation | **DONE** | `73975a2` | Dokumentasi, ADR 001–005, schema draft, source registry, asset policy, `.gitignore`, env checker selesai. |
| Phase 1 | Frontend Foundation | **DONE** | `8a53cbf` | React + TS + Vite + Tailwind dark-first UI, 13 modul/halaman berlabel mock, SVG konseptual, `typecheck`/`lint`/`vitest` (4/4)/`build` PASS (`dist 0.29 MB`). |
| Phase 2 | Backend & Database | **DONE** | `18baeb4` | FastAPI, SQLAlchemy 2.x, SQLite FTS5, Alembic `b0b908598ce7`, Argon2 + cookie session + CSRF + RBAC, seed idempoten, frontend auth/API client. Pytest 4/4 & Vitest 4/4 PASS. |
| Phase 3 | Learning & Assessment Engine | **DONE** | Commit Phase 3 | Progress/notes/bookmarks API, FTS5 global search UI, question bank, timed exam immutable snapshots, CCNA v1.1/v2.0 verified (Feb 2/3, 2027). Pytest 6/6 & Vitest 4/4 PASS. |
| Phase 4 | Virtual Lab Center | **DONE** | `7e61d53` | 10 lab; file per lab; React Flow schematic interaktif; CIDR/VLSM; checklist/rubric; evidence API. Backend 11/11, frontend Vitest 4/4, typecheck/lint/build PASS. |
| Phase 5 | Cybersecurity Center | **DONE** | `f9b6e3c` | User-scoped SOC triage + 7-stage IR; bounded log import; OWASP Top 10:2025/WSTG v4.2 lessons; 21 authored security labs; safe fixtures; Question Bank/Exam and Skill Matrix integration. Additive migrations through `a146bf80dc3a`. Backend 37/37, frontend 11/11; quality checks and audit pass. |
| Phase 6 | Career Simulation & Analytics | **DONE** | Commit Phase 6D | 6A (NOC/NE), 6B (SOC/SysAdmin + evidence linking), 6C (Skill Matrix history/gap/recommendations/portfolio), dan 6D (PCAP/PCAPNG & Nmap XML `defusedxml` parser, Content Admin versioning/RBAC, GNS3 evaluation) selesai. Backend 43/43, frontend 13/13 PASS. |
| Phase 7 | Integration, Offline & Final QA | **IN PROGRESS (automated checks pass; audit/review pending)** | Phase 7C integration-test branch | Backend 47/47 tanpa warning; frontend Vitest 14/14, typecheck, lint, dan build lulus. npm audit menunggu koneksi registry; review accessibility/responsif/browser masih pending. Lihat [release readiness](docs/RELEASE_REPORT.md). |

## Environment Aktual (Terverifikasi 2026-12-22)

- **OS:** Windows 11 (`NT 10.0.26300.0`)
- **CPU:** 4 logical processors
- **Disk `C:`:** `494,4 GB` total / `123,1 GB` kosong (baseline spec ~150 GB)
- **Git:** `2.47.1.windows.1`
- **Node.js / npm:** `v24.18.0` / `11.16.0` (via `npm.cmd` + per-process cleared `OPENSSL_CONF`)
- **Python / SQLite:** `3.12.4` (`pip 24.0`, `venv` tersedia) / `3.45.3` (`FTS5: OK`)
- **Browser:** Chrome & Edge tersedia
- **Lab Tools:** VMware Workstation, VirtualBox, Wireshark, Cisco Packet Tracer 8.2.1 & 8.2.2, `winget`
- **Belum terdeteksi di PATH/standar:** `nmap`, `mkcert`, `gns3`, `openssl`

## Keputusan Arsitektur Aktif

- [ADR-001](file:///c:/Users/nando/NEXUS/docs/ADR/ADR-001-workspace-layout.md) — Workspace root `c:\Users\nando\NEXUS` & `.docx` dipertahankan utuh.
- [ADR-002](file:///c:/Users/nando/NEXUS/docs/ADR/ADR-002-node-npm-openssl-mitigation.md) — Mitigasi `npm.cmd` & `OPENSSL_CONF` per-proses.
- [ADR-003](file:///c:/Users/nando/NEXUS/docs/ADR/ADR-003-local-first-sqlite-fts5.md) — Local-first SQLite + FTS5 + Repository/Service layer.
- [ADR-004](file:///c:/Users/nando/NEXUS/docs/ADR/ADR-004-authentication-rbac-security.md) — Cookie session `HttpOnly` + CSRF + Argon2 + Backend RBAC.
- [ADR-005](file:///c:/Users/nando/NEXUS/docs/ADR/ADR-005-lan-access-https-pwa.md) — Default `localhost`, LAN & Local HTTPS opt-in di Phase 7.

## Risiko & Issue Terbuka

- **Node.js v24 compatibility:** Perlu diverifikasi saat instalasi Vite/Vitest/Playwright di Phase 1.
- **Ruang disk C: 123,1 GB kosong:** Jaga ukuran dependency, asset, dan backup agar tetap efisien.
- **CCNA v1.1 → v2.0 (Februari 2027):** Wajib memverifikasi URL resmi Cisco sebelum mengaktifkan blueprint CCNA di Phase 3.
- **React Flow topology:** diagram adalah schematic konseptual dari tabel IP, bukan file topologi emulator atau bukti hasil konfigurasi software.
- **Browser E2E:** belum tersedia/running; UI terverifikasi dengan typecheck, lint, Vitest dan build, belum dicek manual pada viewport desktop/mobile.
- **Backend lint/type check:** belum dikonfigurasi; `compileall` dan Pytest dijalankan.
- **Dependency audit:** `npm audit` 0 vulnerabilities setelah upgrade kompatibel ke Vitest 5, jsdom 31, React Router 7; lihat `docs/security/SECURITY_AUDIT_REPORT.md`.
- **Starlette:** `httpx2` menjadi backend TestClient; full pytest tidak lagi menghasilkan deprecation warning.
- **Phase 5 SOC slice (2026-12-23):** backend 14/14 dan frontend Vitest 7/7; migration `c71a9d32e841` diuji dari DB kosong. Frontend lint/typecheck/build lulus. Penyimpanan membutuhkan login dan backend aktif; dataset preview lokal tetap tersedia offline.
- **Phase 5 Incident Response (2026-12-23):** revision `43eace1a1f62` menambahkan incident, status history, checklist, timeline, evidence, notes, assessment, dan report. Backend 21/21, frontend Vitest 8/8, migration kosong + Alembic check, lint/typecheck/build lulus. UI belum diuji manual/Playwright.
- **Phase 5 Safe Log Import (2026-12-23):** bounded UTF-8 RFC3164-style auth/syslog + NEXUS JSONL preview/import/history/detail/export, user-scoped file storage and SOC triage integration. Backend suite 32/32; frontend Vitest 9/9, lint/typecheck/build pass; empty DB migration through `39d6d866c350` and Alembic drift check pass. Default dev DB is behind head and was not upgraded.
- **Phase 5 completion (2026-12-23):** 21 authored local/synthetic security labs include all required fields and safe Nmap XML/PCAP/web fixtures; scored rubric feeds user-scoped Skill Matrix API/UI. OWASP/WSTG content is in Question Bank and exam. Backend 37/37 without warnings; frontend 11/11, typecheck/lint/build pass; npm audit 0; full migration chain through `a146bf80dc3a` and Alembic drift check pass. See `TEST_REPORT.md` and `docs/security/`.
- **Phase 5 OWASP/WSTG Curriculum (2026-12-23):** official Top 10:2025 and WSTG v4.2 references verified; 10+1 lessons seeded in the searchable Cybersecurity course; backend 34/34, frontend 9/9, typecheck/lint/build pass. Existing progress is user scoped; formative rubric does not itself affect Skill Matrix.
