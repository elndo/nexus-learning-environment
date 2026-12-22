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
