# NEXUS — NEXT SESSION

**Phase 7A checkpoint:** Selesai (2026-12-29). Backend 44/44, Frontend Vitest 14/14, typecheck/lint/build PASS.

## Langkah Berikutnya — Phase 7B (Backup, Restore & LAN Access)
1. Implementasikan `app/api/routes/backups.py` (admin-only RBAC + CSRF):
   - Buat backup `.zip` di `backups/` berisi konsisten snapshot SQLite (`sqlite3.Connection.backup`), `manifest.json` (app version, timestamp, daftar file & SHA-256 checksum), serta direktori `data/evidence/` opsional.
   - Verifikasi integritas (`POST /api/backups/{filename}/verify`), download aman (`attachment` + `nosniff`), dan restore preview/confirmation/validation (`POST /api/backups/restore/preview` + `POST /api/backups/restore` dengan `confirm_overwrite=true`, validasi path zip anti-ZipSlip, validasi checksum manifest & SQLite integrity check sebelum menimpa DB aktif!).
   - Uji restore ke salinan database terpisah pada test suite agar tidak pernah merusak DB dev.
2. Tambahkan UI Backup & Restore di `SettingsPage.tsx` (hanya untuk Administrator).
3. Dokumentasikan LAN opt-in, Local HTTPS (`mkcert`), dan Windows Firewall guidance di `docs/guides/LAN_HTTPS_AND_FIREWALL.md` + skrip opt-in `scripts/start-lan-optin.ps1`.
4. Lanjutkan ke Phase 7C (Full System Integration) dan Final QA.

## Final Phase 5 result
- Bounded UTF-8 auth.log/RFC3164-style syslog and NEXUS JSONL import with preview/history/detail/export, owner isolation and SOC triage connection. Supported formats and timestamp assumption are in `docs/security/LOG_IMPORT_FORMAT_SUPPORT.md`.
- Persistent SOC triage and seven-stage Incident Response remain intact.
- OWASP Top 10:2025 (10 original lessons) and WSTG v4.2 (12 category checklist) are searchable/readable/progress-enabled in the Cybersecurity course, with versioned sources and date. Five security questions enter Question Bank and exam.
- 21 security labs span Blue Team, Network Security, Web Security, and Vulnerability Management, with scope, assessment, evidence, verification and cleanup. Static synthetic Nmap XML, PCAP, and web fixtures are available.
- Lab completion requires full rubric scores. Skill Matrix API/UI uses scored exam objectives or lab rubric; lesson completion/checklists alone create no skill score.
- Final checks: backend 37/37, frontend 11/11, TypeScript, ESLint, production build, migration from empty DB through `a146bf80dc3a`, Alembic check clean, npm audit 0, no pytest warning.

## Recommended Phase 6 order
1. Audit current Career Simulation tickets/APIs and make role-track scenarios persistent, user-scoped, submitted, and objectively scored.
2. Expand Skill Matrix from Phase 5 scored sources to competency requirements, history, evidence detail and recommendations; do not grant score from opening a lesson.
3. Implement safe PCAP/PCAPNG metadata parsing and Nmap XML import using bounded uploads and `defusedxml`; only learner-owned/authorized files, no scan execution.
4. Implement content administration lifecycle, version history, source/asset license metadata, validation and audit log.
5. Add integration tests for ticket resolution, assessment persistence, evidence export, import limits, authorization, and migration; update docs/checkpoints.

## Known limitations / handoff
- No manual/Playwright desktop/mobile review; do this during Phase 7 if a browser environment is available.
- Backend Ruff/mypy tooling is not configured; Pytest and `compileall` pass.
- Vitest 5 prints a jsdom-per-test-file performance advisory; test isolation was kept intact. All 11 tests pass.
- Static web case fixtures are non-executable; no intentionally vulnerable web server is exposed.
- Lab rubric is learner-scored and does not independently verify real actions.
- The default developer SQLite database was not changed and is behind migration head. The updated launcher will apply the additive migration and idempotent seed on its next run. Back up user data before any release operation; only disposable test databases were migrated here.
