# CHANGELOG — NEXUS

Semua perubahan signifikan per fase dicatat di file ini.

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
