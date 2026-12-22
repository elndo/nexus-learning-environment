# NEXT SESSION — NEXUS

**Checkpoint terakhir:** Phase 4 — Virtual Lab Center, implementasi berjalan (2026-12-22).

## Status dan lanjutan

Phase 3 sudah selesai pada commit `328aed9`. Perubahan Phase 4 mencakup route katalog/detail/attempt, upload dan download evidence, kalkulator IPv4 CIDR, UI Labs, file konfigurasi, dan tes backend. Perubahan tersebut sudah dicatat dalam checkpoint Git terbaru.

Lanjutkan Phase 4 dengan urutan berikut:

1. Pulihkan Python 3.12/venv backend (interpreter path di `.venv` sudah tidak tersedia), lalu jalankan `pytest` termasuk `tests/test_phase4_labs.py`.
2. Periksa dan perbaiki temuan dari pengujian API upload/path traversal; pertimbangkan pembatasan request multipart sebelum parsing.
3. Tambahkan kalkulator alokasi VLSM interaktif dan tes unit/integrasi.
4. Lengkapi katalog lab Phase 4 (subnetting/VLSM, VLAN/STP, routing, layanan, Linux, Wireshark, panduan Nmap authorized) serta topology viewer React Flow sesuai acceptance criteria.
5. Jalankan pemeriksaan backend dan frontend sekuensial; perbarui dokumentasi dan checkpoint setelah acceptance criteria Phase 4 terpenuhi.

## Hasil tes sesi ini

- Frontend `typecheck`: PASS.
- Frontend `lint`: PASS.
- Frontend Vitest: 4/4 PASS.
- Frontend production build: PASS.
- Backend Phase 4 pytest: BLOCKED — virtualenv meminta Python yang sudah tidak ada dan tidak ada Python terpasang yang terdaftar (`py -0p`).

Ikuti batasan di `TASK_BACKLOG.md`: eksekusi sekuensial, server loopback, tanpa Docker Desktop, tanpa perubahan environment Windows global tanpa izin.
