# NEXUS — Network Engineering & Cybersecurity Learning Environment

Aplikasi pembelajaran lokal (*local-first*) untuk **Network Engineering**, **Linux & IT Infrastructure**, dan **Cybersecurity** yang menggabungkan materi terstruktur, blueprint sertifikasi, question bank & exam engine, virtual lab center, cybersecurity center, simulasi karier (NOC, Network Engineer, IT Infrastructure, SOC), serta skill matrix berbasis evidence.

> **Source of Truth:** [NEXUS_Master_Project_Specification_for_Antigravity.docx](file:///c:/Users/nando/NEXUS/NEXUS_Master_Project_Specification_for_Antigravity.docx) (v1.0, 22 Desember 2026)  
> **Salinan Markdown terstruktur:** [docs/MASTER_PROJECT_SPECIFICATION.md](file:///c:/Users/nando/NEXUS/docs/MASTER_PROJECT_SPECIFICATION.md)

## Status Proyek

Lihat [PROJECT_STATUS.md](file:///c:/Users/nando/NEXUS/PROJECT_STATUS.md) dan [NEXT_SESSION.md](file:///c:/Users/nando/NEXUS/NEXT_SESSION.md) untuk status fase terbaru, hasil uji, dan langkah selanjutnya.

## Arsitektur Singkat

- **Frontend:** React + TypeScript + Vite + Tailwind CSS + React Router + React Flow + Recharts (`apps/frontend/`)
- **Backend:** FastAPI + SQLAlchemy 2.x + Pydantic v2 + Alembic (`apps/backend/`)
- **Database:** SQLite 3.45.3 + FTS5 full-text search (tersimpan lokal di `data/`)
- **Akses Default:** `127.0.0.1` / `http://localhost` (tanpa eksposur internet publik secara default; akses LAN & Local HTTPS bersifat *opt-in*)
- **Hardware Target:** Windows 11, Intel Core i3-1115G4 (2C/4T), RAM 8 GB, tanpa prasyarat Docker Desktop

## Struktur Folder

```text
NEXUS/
├── NEXUS_Master_Project_Specification_for_Antigravity.docx
├── README.md
├── PROJECT_STATUS.md
├── TASK_BACKLOG.md
├── CHANGELOG.md
├── NEXT_SESSION.md
├── TEST_REPORT.md
├── docs/
│   ├── MASTER_PROJECT_SPECIFICATION.md
│   ├── ADR/
│   ├── architecture/
│   ├── content-guidelines/
│   └── phases/
├── references/
│   ├── source-registry.csv
│   └── licenses/
├── assets/
│   ├── diagrams/
│   ├── screenshots/
│   ├── vendor-media/
│   └── lab-files/
├── apps/
│   ├── frontend/
│   └── backend/
├── data/          # Gitignored runtime DB & uploaded evidence
├── tests/         # Integration & E2E suites
├── scripts/       # Environment, dev, backup & restore helpers
└── backups/       # Gitignored local backups
```

## Pemeriksaan Environment Windows

Jalankan skrip berikut untuk memverifikasi toolchain tanpa mengubah konfigurasi global Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check-env.ps1
```

> **Catatan Windows lokal:** Pada mesin ini, `npm.ps1` diblokir oleh PowerShell ExecutionPolicy (`Undefined`) dan environment variable `OPENSSL_CONF=C:\xampp\apache\conf\openssl.cnf` memicu error pada `node.exe`. Skrip NEXUS selalu menggunakan `npm.cmd` dengan `OPENSSL_CONF` dikosongkan hanya pada scope proses. Lihat [ADR-002](file:///c:/Users/nando/NEXUS/docs/ADR/ADR-002-node-npm-openssl-mitigation.md).

## Keamanan & Batasan Etis

- Tidak ada eksekusi shell command arbitrer dari browser.
- Semua lab keamanan dan praktik ofensif dibatasi secara ketat pada lingkungan lab lokal yang terisolasi dan diotorisasi.
- Jangan memindai atau menguji jaringan publik atau sistem pihak ketiga.
- Soal latihan bersifat orisinal; tidak menyalin *exam dump*.

## Phase 5 Cybersecurity Center

Phase 5 menyediakan SOC triage persisten, incident response tujuh tahap, bounded import `auth.log`/RFC3164-style syslog dan NEXUS JSONL, OWASP Top 10:2025/WSTG v4.2 curriculum, serta 21 scoped security labs. Format impor, sumber curriculum, isolation guide, catalog lab, dan security audit ada di `docs/security/`.

Jalankan `scripts/start-dev.ps1` untuk penggunaan lokal. Launcher menjalankan `alembic upgrade head` dan seed idempoten sebelum backend/frontend; migration Phase 5 bersifat additive. Untuk menjalankan manual dari `apps/backend`, jalankan `.venv\Scripts\python.exe -m alembic upgrade head` lalu `.venv\Scripts\python.exe -m app.seed`.
