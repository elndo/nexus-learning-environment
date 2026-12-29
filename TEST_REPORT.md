# TEST REPORT — NEXUS

Laporan hasil pengujian aktual per fase. Hanya pengujian yang benar-benar dijalankan dan diverifikasi yang dicatat di sini.

## Phase 0 — Foundation (2026-12-22)

| Pemeriksaan | Perintah / Metode | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Workspace contents | `Get-ChildItem -Force c:\Users\nando\NEXUS` | File `.docx` asli utuh, tidak tertimpa. | PASS |
| Git repo init | `git init` | Repository berhasil diinisialisasi di `C:/Users/nando/NEXUS/.git/`. | PASS |
| Environment script | `powershell -ExecutionPolicy Bypass -File .\scripts\check-env.ps1` | Seluruh toolchain terdeteksi; `npm.cmd` `11.16.0`, Python `3.12.4`, SQLite `3.45.3` FTS5 OK, Disk C: `122.7GB` kosong. | PASS |
| npm wrapper | `cmd /c scripts\npm-nexus.cmd --version` | `11.16.0` tanpa OpenSSL error. | PASS |
| SQLite FTS5 probe | `python -c "... CREATE VIRTUAL TABLE t USING fts5(x)..."` | `sqlite3: 3.45.3`, `FTS5: OK`. | PASS |
| Node/npm mitigation | `$env:OPENSSL_CONF=""; npm.cmd --version` | `11.16.0` (tanpa OpenSSL error). | PASS |
| Disk free check | `python -c "import shutil; ..."` | `C: total=494.4GB free=123.1GB used=371.2GB`. | PASS |

### Unresolved Issues / Risks
- `Get-CimInstance` diblokir oleh sandbox sehingga kapasitas RAM live tidak terbaca langsung (diasumsikan 8 GB sesuai spec baseline).
- `npm.ps1` gagal karena ExecutionPolicy `Undefined`; dimitigasi dengan `npm.cmd` (ADR-002).
- `OPENSSL_CONF=C:\xampp\apache\conf\openssl.cnf` memicu error di `node.exe`; dimitigasi per-proses (ADR-002).

## Phase 1 — Frontend Foundation (2026-12-22)

| Pemeriksaan | Perintah | Hasil Aktual | Status |
| --- | --- | --- | --- |
| TypeScript check | `scripts\npm-nexus.cmd run typecheck` | Zero errors (`tsc --noEmit`). | PASS |
| ESLint | `scripts\npm-nexus.cmd run lint` | Zero errors / warnings. | PASS |
| Unit / UI tests | `scripts\npm-nexus.cmd run test` | `src/App.test.tsx`: 4/4 passed (`1345ms`). | PASS |
| Production build | `scripts\npm-nexus.cmd run build` | `dist/index.html 0.81 kB`, `index.css 20.66 kB`, `index.js 270.97 kB` (gzip `81.04 kB`). | PASS |
| Disk footprint | Python folder size check | `node_modules: 174.1MB`, `dist: 0.29MB`. | PASS |

### Unresolved Issues / Risks (Phase 1)
- `npm install` melaporkan `10 vulnerabilities (4 moderate, 3 high, 3 critical)` — akan diaudit detail dengan `npm audit` pada Phase 7 (Security Review).
- Verifikasi visual browser desktop/mobile (Playwright / browser check) dijadwalkan setelah integrasi backend atau pada QA akhir.

## Phase 2 — Backend & Database (2026-12-22)

| Pemeriksaan | Perintah | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Alembic migration | `alembic revision --autogenerate && alembic upgrade head` | Revision `b0b908598ce7` berhasil diterapkan pada SQLite. | PASS |
| Idempotent seed (x2) | `python -m app.seed` (dua kali) | Identik: `paths: 4, courses: 4, lessons: 4, questions: 5, labs: 3, tickets: 4, sources: 29, fts_indexed: 49`. | PASS |
| Backend integration tests | `pytest -v` (di luar sandbox karena `socketpair`) | `tests/test_phase2_api.py`: 4/4 passed (`5.20s`), 1 deprecation warning (`httpx2`). | PASS |
| Frontend checks after API wiring | `typecheck`, `lint`, `vitest`, `build` | Zero TS/lint errors, Vitest 4/4 passed, `dist/assets/index-dOvdpTYQ.js` (`279.52 kB`, gzip `83.49 kB`). | PASS |
| Disk footprint | Python folder size check | `apps/backend/.venv: 72.4MB`, `data/: 0.66MB`. | PASS |

## Phase 3 — Learning & Assessment Engine (2026-12-22)

| Pemeriksaan | Perintah | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Backend tests | `pytest -v` (di luar sandbox) | 6/6 passed (`7.10s`), termasuk uji snapshot immutability & cross-user isolation. | PASS |
| CCNA vendor check | Web search Cisco Learning Network | Terverifikasi: v1.1 last test `2027-02-02`, v2.0 first test `2027-02-03`. | PASS |
| Frontend checks | `typecheck`, `lint`, `vitest`, `build` | Zero TS/lint errors, Vitest 4/4 passed, `dist/assets/index-D_0JFge0.js` (`288.66 kB`, gzip `86.15 kB`). | PASS |

## Phase 4 — Virtual Lab Center (2026-12-22)

| Pemeriksaan | Perintah / Metode | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Backend integration + security tests | `apps/backend/.venv/Scripts/python.exe -m pytest -v -p no:cacheprovider --basetemp=.pytest-tmp` | 11/11 passed: Phase 2 API, Phase 3 learning/exam, Phase 4 catalog, upload gate, allowlist/magic bytes, file-size limits, user ownership, download headers, traversal, CIDR/VLSM allocation. | PASS |
| Empty database migration | `NEXUS_DB_PATH=.pytest-tmp/migration-verify.db python -m alembic upgrade head` | Initial migration `b0b908598ce7` applied successfully to throwaway SQLite DB. | PASS |
| Backend syntax | `python -m compileall -q app` | No Python syntax errors. No backend lint/typecheck command is configured in the repository. | PASS |
| Frontend typecheck | `scripts/npm-nexus.cmd run typecheck` | `tsc --noEmit` completed with zero errors. | PASS |
| Frontend lint | `scripts/npm-nexus.cmd run lint` | ESLint completed without errors. | PASS |
| Frontend tests | `scripts/npm-nexus.cmd test` | Vitest: `src/App.test.tsx`, 4/4 passed, including lazy-loaded lab detail and safety boundary. | PASS |
| Production build | `scripts/npm-nexus.cmd run build` | Vite build passed; app JS 283.15 kB, lazy Labs JS 276.62 kB (94.20 kB gzip), no chunk-size warning. | PASS |

### Phase 4 limitations

- React Flow diagrams are conceptual schematics generated from lab IP tables; they do not claim to represent a tested Packet Tracer/VMware project.
- No Playwright/manual desktop-mobile browser review ran in this phase.
- `TestClient` emits one Starlette deprecation warning about the current `httpx` integration; it does not fail tests.
- npm reported 10 vulnerabilities during the React Flow install (4 moderate, 3 high, 3 critical). Dependency review is still open for Phase 7.

## Phase 5 — Cybersecurity Center (initial vertical slice, 2026-12-22)

| Pemeriksaan | Perintah / Metode | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Auth-log parser unit tests | `scripts/npm-nexus.cmd test` | Parser classifies failed/accepted events and keeps malformed records visible: 2/2 passed. | PASS |
| Frontend suite | `scripts/npm-nexus.cmd test` | Combined Vitest: 7/7 passed, including event summary, search/filter, and required defensive scope acknowledgment. | PASS |
| Typecheck and lint | `scripts/npm-nexus.cmd run typecheck` / `run lint` | No TypeScript or ESLint errors. | PASS |
| Production build | `scripts/npm-nexus.cmd run build` | Build passed; initial JS 308.61 kB, lazy React Flow topology chunk 256.14 kB (88.79 kB gzip). | PASS |

Phase 5 remains IN PROGRESS. The initial UI review state was session-only; the SOC persistence milestone below replaces it with saved user-scoped triage evidence.

## Phase 5 — SOC persistence milestone (2026-12-23)

| Pemeriksaan | Perintah / Metode | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Backend integration | `.venv\Scripts\python.exe -m pytest -v -p no:cacheprovider --basetemp=.pytest-tmp` | 14/14 passed; termasuk dataset timeline, threshold alert, evidence window, T1110 candidate, CSRF, persistent history, snapshot, dan isolasi antar user. | PASS |
| Empty DB migration | `NEXUS_DB_PATH=.pytest-tmp\migration-phase5.db python -m alembic upgrade head` | Initial schema dan additive revision `c71a9d32e841` berhasil diterapkan ke DB sementara. | PASS |
| Frontend typecheck/lint/build | `npm run typecheck`, `npm run lint`, `npm run build` | Seluruh perintah lulus tanpa error. | PASS |
| Frontend tests | `npm test` | Vitest 7/7 passed; termasuk perilaku preview saat backend offline. | PASS |
| Diff hygiene | `git diff --check` | Tidak ada whitespace error. Git memberi peringatan normal CRLF untuk file yang diedit. | PASS |

Satu warning backend masih tersisa: Starlette `TestClient` memperingatkan integrasi `httpx` dan menyarankan `httpx2`; belum diubah karena perlu evaluasi kompatibilitas dependency. Vitest perlu dijalankan di luar sandbox pada environment ini karena akses bundler ke direktori induk ditolak sandbox.

## Phase 5 — Incident Response workflow (2026-12-23)

| Pemeriksaan | Perintah / Metode | Hasil Aktual | Status |
| --- | --- | --- | --- |
| Backend integration | `.venv\Scripts\python.exe -m pytest -v -p no:cacheprovider --basetemp=.incident-check\pytest-release` | 21/21 passed; tests mencakup 7 stage, checklist claim, invalid/backward/skip transitions, CSRF, cross-user incident dan lab evidence, timeline sort, assessment/report, serta reload app. | PASS |
| Empty database migration | `NEXUS_DB_PATH=.incident-check\empty.db python -m alembic upgrade head` | Initial schema, SOC triage `c71a9d32e841`, dan incident workflow `43eace1a1f62` sukses. | PASS |
| Alembic drift check | `python -m alembic check` | No new upgrade operations detected. | PASS |
| Backend syntax | `python -m compileall -q app` | Tidak ada syntax error. | PASS |
| Frontend checks | `npm run lint`, `npm run typecheck`, `npm run build` | Semua lulus; output bundle initial JS 329.05 kB (96.56 kB gzip), lazy Lab topology JS 256.14 kB (88.79 kB gzip). | PASS |
| Frontend tests | `npm test` | Vitest 8/8; termasuk API-backed create/detail pada Incident Response workspace. | PASS |

### Limitations

- UI belum diverifikasi manual di browser desktop/mobile atau Playwright; automated interaction coverage saat ini menguji pembuatan incident dari triage dan render alert/evidence.
- Satu Starlette `TestClient` deprecation warning terkait integrasi `httpx` tetap ada.
- Stage transition dan action type merekam pernyataan analis; NEXUS tidak memverifikasi tindakan operasional secara independen.
## Phase 5 — Safe Log Import (2026-12-23)

| Check | Result | Status |
| --- | --- | --- |
| Backend suite | Pytest 32/32 passed, including parser bounds, malformed input, preview/import, CSRF, owner isolation, persistence, export, traversal-safe names, and triage use. | PASS |
| Frontend suite | Vitest 9/9 passed, including preview, import confirmation, and opening saved dataset. | PASS |
| Frontend quality | ESLint, TypeScript typecheck, and production build passed. | PASS |
| Migration | Empty SQLite database upgraded through `39d6d866c350`; Alembic reported no drift. Default development DB remains behind head and was not modified. | PASS |
| Python syntax | `compileall -q app` passed. | PASS |

One existing Starlette/httpx deprecation warning remains. Supported formats, bounds, timestamp assumptions, and unsupported inputs are documented in `docs/security/LOG_IMPORT_FORMAT_SUPPORT.md`.

## Phase 5 — OWASP/WSTG Curriculum (2026-12-23)

| Check | Result | Status |
| --- | --- | --- |
| Official source/version review | Top 10:2025 and WSTG v4.2 stable confirmed; WSTG 5.0 remains development. | PASS |
| Curriculum API and seed | 10 Top 10 lessons + WSTG checklist are idempotently seeded into the existing Cybersecurity course; detail, source metadata, FTS search and learning-path course linkage verified. | PASS |
| Progress and formative assessment | Authenticated learner completion persists through existing user-scoped learning API. Lessons provide knowledge checks and explicit formative rubrics. | PASS |
| Backend | Full Pytest 34/34 passed; focused curriculum tests 2/2; compileall passed. | PASS |
| Frontend | Vitest 9/9, typecheck, lint, production build passed. | PASS |

Phase 5 remains open: security lab completeness/evidence workflow and assessment-to-Skill-Matrix integration have not yet been verified.

## Phase 5 — Final Integration and Security QA (2026-12-23)

| Check | Result | Status |
| --- | --- | --- |
| Backend full suite | Pytest 37/37 passed across auth/API, learning/exam, lab, SOC, incident, log import, OWASP/WSTG, and Skill Matrix tests. | PASS |
| Backend migration | Empty SQLite database upgraded through `a146bf80dc3a`; `alembic check` reports no new operations. The existing developer DB was not upgraded. | PASS |
| Backend syntax | `compileall -q app` passed. Starlette warning cleared by `httpx2`; no warnings in final full pytest output. | PASS |
| Frontend tests | Vitest 11/11 in 6 files, including import preview/persistence, API-backed incident, scored lab completion, and API-backed Skill Matrix. | PASS |
| Frontend static quality | TypeScript typecheck and ESLint passed. | PASS |
| Production build | Vite 6.4.6 build passed; initial JS 354.86 kB (104.72 kB gzip); lazy topology chunk 256.15 kB (88.78 kB gzip). | PASS |
| npm security | `npm audit --json`: 0 vulnerabilities after no-force upgrades; details in `docs/security/SECURITY_AUDIT_REPORT.md`. | PASS |
| API / data integration | Owner-isolated imported datasets feed SOC triage; incidents retain snapshots; labs require complete scored rubrics; user-scoped Skill Matrix counts exams/lab rubric, not lesson completion. | PASS |
| Safety fixtures | Nmap XML is synthetic and explicitly states no scan occurred; PCAP is two synthetic ICMP packets; web fixture is static, non-executable case data. | PASS |

### Remaining quality limitations

- No Playwright or manual desktop/mobile browser review was run.
- Backend mypy/Ruff tooling is not configured; tests and `compileall` are the backend checks.
- Vitest prints a performance advisory because jsdom is created once per test file; isolation was retained rather than sharing browser state. Current full test run is 11 tests and completed successfully.
- Static web security case cards do not provide an intentionally vulnerable live web server. This is deliberate to keep the MVP local and avoid exposing a vulnerable service.
- Rubric ratings and scope acknowledgments are learner assessments/attestations, not independent proof of operational execution.
- Existing developer SQLite DB remains behind migration head; only disposable empty databases were upgraded for validation.

## Phase 6A — Career Simulation: NOC & Network Engineer (2026-12-25)

| Check | Command | Actual Result | Status |
| --- | --- | --- | --- |
| Backend syntax | `python -m compileall -q app` | Zero syntax errors. | PASS |
| Backend full suite | `pytest -v -p no:cacheprovider` | 39/39 passed (`45.04s`), termasuk `test_phase6a_career.py` (auth, CSRF, draft/submit/history, user isolation, heuristic limitation) dan perbaikan test timeline `test_incident_response.py`. | PASS |
| Frontend static quality | `npm-nexus.cmd run typecheck && lint` | Zero TypeScript / ESLint errors. | PASS |
| Frontend unit/UI tests | `npm-nexus.cmd run test` | 12/12 passed across 7 files (`CareerPage.test.tsx` 1/1). | PASS |
| Frontend production build | `npm-nexus.cmd run build` | Passed; `index-y-q39jyu.js 362.29 kB` (gzip `106.27 kB`), `LabTopology` lazy `256.15 kB`. | PASS |

### Batasan Evaluasi Phase 6A
- Penilaian otomatis laporan tiket menggunakan heuristik (kecocokan kata kunci teknis 40%, checklist 30%, kelengkapan panjang teks 30%). Skor ini hanya indikasi formatif, tidak memverifikasi eksekusi perintah pada perangkat jaringan nyata.

## Phase 6B — SOC Analyst & System Administrator Simulation (2026-12-25)

| Check | Command | Actual Result | Status |
| --- | --- | --- | --- |
| Empty DB migration | `alembic upgrade head && alembic check` | Upgrade sampai `6b1000000001` (`add career_attempt_evidence`) sukses pada DB kosong, tanpa drift. | PASS |
| Backend full suite | `pytest -v -p no:cacheprovider` | 40/40 passed (`72.51s`), termasuk `test_phase6b_soc_sysadmin.py` (SOC Analyst, SysAdmin, evidence linking, cross-user rejection). | PASS |
| Frontend quality & tests | `typecheck && lint && test && build` | Zero errors, Vitest 12/12 passed, Vite build `index-BudJM-23.js` (`364.33 kB`, gzip `106.77 kB`). | PASS |

## Phase 6C — Skill Matrix, Gap Recommendations & Portfolio (2026-12-29)

| Check | Command | Actual Result | Status |
| --- | --- | --- | --- |
| Backend full suite | `pytest -v -p no:cacheprovider` | 41/41 passed (`37.72s`), termasuk `test_phase6c_skills.py` (no lesson-only score, recommendations, user isolation, JSON portfolio headers). | PASS |
| Frontend quality & tests | `typecheck && lint && test && build` | Zero errors, Vitest 12/12 passed (`SkillsPage.test.tsx`), Vite build `index-NPOtbuJ9.js` (`366.79 kB`, gzip `107.32 kB`). | PASS |

## Phase 6D — Safe Importers, Content Admin & GNS3 Eval (2026-12-29)

| Check | Command | Actual Result | Status |
| --- | --- | --- | --- |
| Backend syntax & full suite | `compileall -q app && pytest -v -p no:cacheprovider` | 43/43 passed (`52.77s`), termasuk `test_phase6d_imports_admin.py` (PCAP magic/packet count, Nmap XML `defusedxml` + XXE rejection, user isolation, Admin lifecycle/versions/media/RBAC). | PASS |
| Frontend quality & tests | `typecheck && lint && test && build` | Zero errors, Vitest 13/13 passed (`AdminPage.test.tsx`), Vite build `index-DSD3id6L.js` (`375.64 kB`, gzip `109.02 kB`). | PASS |

## Phase 7A — PWA & Explicit Offline Lesson Packs (2026-12-29)

| Check | Command | Actual Result | Status |
| --- | --- | --- | --- |
| Backend full suite | `pytest -v -p no:cacheprovider` | 44/44 passed (`42.87s`), termasuk `test_phase7a_offline.py` (PII-free packs, 404 handling). | PASS |
| Frontend quality & tests | `typecheck && lint && test && build` | Zero errors, Vitest 14/14 passed (`offlinePacks.test.ts`), Vite build `index-Ca_LYp8A.js` (`382.11 kB`, gzip `110.68 kB`). | PASS |

## Phase 7B — Backup, Restore & LAN Opt-In (2026-12-29)

| Check | Command | Actual Result | Status |
| --- | --- | --- | --- |
| Backend syntax & full suite | `compileall -q app && pytest -v -p no:cacheprovider` | 46/46 passed (`48.73s`), termasuk `test_phase7b_backup_restore.py` (backup, verify, preview, restore ke salinan DB, ZipSlip rejection, Admin RBAC). | PASS |
| Frontend quality & tests | `typecheck && lint && test && build` | Zero errors, Vitest 14/14 passed, Vite build `index-CAJhr9Iz.js` (`386.99 kB`, gzip `111.78 kB`). | PASS |

## Phase 7C — Full System Integration & Final QA (2026-12-29)

| Check | Command / Method | Actual Result | Status |
| --- | --- | --- | --- |
| Cross-module learner journey | `python -m pytest tests/test_phase7c_e2e_integration.py -vv -s` | 1/1 passed in 2.43s in the contributor environment; covers bootstrap, learning, exam, lab evidence, career, Skill Matrix, portfolio, backup/restore, and offline pack. | PASS |
| Backend syntax | `python -m compileall -q app tests` | Completed without syntax errors. | PASS |
| Empty DB migration | `alembic upgrade head` on a temporary SQLite database | Full chain applied through `6b1000000001`. | PASS |
| Alembic drift | `alembic check` on the temporary database | `No new upgrade operations detected.` | PASS |
| Full backend suite after fixture and parser fixes | `python -m pytest tests -vv -s` | 47 passed with no warnings after adding the synthetic SOC fixture and parsing syslog dates with an explicit year. | PASS |
| Backend syntax | `python -m compileall -q app tests` | Completed without syntax errors. | PASS |
| Frontend Vitest | `npm run test` | 15/15 passed across 9 files, including mobile navigation focus trap and Escape/focus restoration. | PASS |
| Frontend typecheck and lint | `npm run typecheck`; `npm run lint` | Both completed with no errors. | PASS |
| Production build | `npm run build` | Passed; lazy route code splitting reduced the entry JS from 373.78 kB (106.85 kB gzip) to 211.27 kB (68.83 kB gzip). LabTopology remains a separate 256.15 kB chunk (88.78 kB gzip); `dist` totals 744 KB. | PASS |
| npm dependency audit | `npm audit --json` | 0 vulnerabilities across 378 resolved dependencies. | PASS |
| Mobile navigation keyboard accessibility | Vitest interaction test | Focus moves into the dialog, wraps at both ends, Escape closes it, and focus returns to the trigger. | PASS |
| Visual accessibility and responsive review | Contributor manual browser review | Contributor reported desktop/mobile views looked safe with no visible issues. | PASS (manual) |
| Browser E2E | `npm run test:e2e` (Playwright 1.66.1 / Chromium) | 2/2 passed: lazy route navigation and mobile keyboard focus behavior. | PASS |
