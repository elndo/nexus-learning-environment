# NEXT SESSION — NEXUS

**Checkpoint terakhir:** Phase 3 — Learning & Assessment Engine selesai (2026-12-22).

## Cara Melanjutkan Tanpa Mengulang Analisis

1. Baca [PROJECT_STATUS.md](file:///c:/Users/nando/NEXUS/PROJECT_STATUS.md) dan [TASK_BACKLOG.md](file:///c:/Users/nando/NEXUS/TASK_BACKLOG.md).
2. Pytest `6/6` (run di luar sandbox) dan Frontend `typecheck`/`lint`/`vitest` (4/4)/`build` lulus.
3. **Langkah berikutnya (Phase 4 — Virtual Lab Center):**
   - Tambahkan template file konfigurasi di `assets/lab-files/`.
   - Tambahkan API `app/api/routes/labs.py`: catalog, detail, checklist/rubric state, safety acknowledgement gate, **secure evidence upload** (allowlist extension + magic bytes, max size, UUID filename, canonical path boundary, download `attachment` + `X-Content-Type-Options: nosniff`, CSRF).
   - Integrasikan `LabsPage.tsx` dengan backend + tambahkan **IPv4 Subnetting / VLSM Calculator** interaktif!
   - Uji keamanan upload & path traversal di `tests/test_phase4_labs.py`.

## Batasan yang Harus Tetap Dipatuhi
- Eksekusi sekuensial (1 build/test per waktu; RAM baseline 8 GB).
- Tidak memakai Docker Desktop, tidak mengubah env global Windows tanpa izin.
- Selalu ikuti `mandatory-secure-web-skills`: no `localStorage`/`sessionStorage` untuk auth token, no `dangerouslySetInnerHTML` tanpa `DOMPurify`, no `alert/confirm/prompt`, bind server testing ke `127.0.0.1` / `localhost`.
