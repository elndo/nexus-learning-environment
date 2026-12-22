# NEXT SESSION — NEXUS

**Checkpoint terakhir:** Phase 0 — Foundation selesai (2026-12-22).

## Cara Melanjutkan Tanpa Mengulang Analisis

1. Baca ringkasan status di [PROJECT_STATUS.md](file:///c:/Users/nando/NEXUS/PROJECT_STATUS.md) dan daftar tugas di [TASK_BACKLOG.md](file:///c:/Users/nando/NEXUS/TASK_BACKLOG.md).
2. Jangan menimpa atau memindahkan `NEXUS_Master_Project_Specification_for_Antigravity.docx` di root.
3. Environment key facts:
   - Windows 11, 4 logical processors, 123,1 GB free on `C:`, Git `2.47.1`, Node `v24.18.0`, npm `11.16.0`, Python `3.12.4`, SQLite `3.45.3` (`FTS5 OK`).
   - Selalu gunakan `npm.cmd` (bukan `npm.ps1`) dan kosongkan `$env:OPENSSL_CONF = ""` di dalam proses saat memanggil Node/npm (lihat `docs/ADR/ADR-002-node-npm-openssl-mitigation.md`).
4. **Langkah berikutnya (Phase 1 — Frontend Foundation):**
   - Validasi dependency frontend (`react`, `react-dom`, `react-router-dom`, `lucide-react`, `tailwindcss`, `vite`, `typescript`, `vitest`, `@testing-library/react`, dll.) via `scan_dependencies` sebelum install.
   - Buat project React + TypeScript + Vite di `apps/frontend/`.
   - Implementasikan design system dark-first charcoal/navy + aksen blue/cyan dan responsive navigation shell.
   - Implementasikan semua halaman utama dengan representative data berlabel jelas (`Representative Mock Data`).
   - Jalankan typecheck, lint, Vitest unit test, production build, dan commit checkpoint Phase 1.

## Batasan yang Harus Tetap Dipatuhi
- Eksekusi sekuensial (1 build/test per waktu; RAM baseline 8 GB).
- Tidak memakai Docker Desktop, tidak mengubah env global Windows tanpa izin.
- Selalu ikuti `mandatory-secure-web-skills`: no `localStorage`/`sessionStorage` untuk auth token, no `dangerouslySetInnerHTML` tanpa `DOMPurify`, no `alert/confirm/prompt`, bind server testing ke `127.0.0.1` / `localhost`.
