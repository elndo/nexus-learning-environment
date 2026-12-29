# GNS3 API Integration Evaluation (Phase 6D)

- **Tanggal evaluasi:** 2026-12-29
- **Status pada host Windows 11:** **TIDAK TERINSTAL / TIDAK AKTIF** (`gns3` tidak ditemukan di PATH maupun lokasi standar; baseline host memakai VMware Workstation Pro, Ubuntu Server VM, MikroTik CHR, dan Cisco Packet Tracer 8.2.1/8.2.2).
- **Keputusan:** Integrasi langsung ke GNS3 REST API (`https://api.gns3.net/en/latest/endpoints.html`) **tidak diaktifkan** pada rilis lokal MVP ini karena:
  1. Tidak ada server GNS3 lokal yang dapat diuji dan diverifikasi versinya secara nyata pada host.
  2. Menambahkan client API tanpa instance terverifikasi melanggar aturan untuk tidak mengklaim integrasi yang belum diuji.
  3. Batasan RAM 8 GB lebih efisien menggunakan lab statis/VMware/Packet Tracer tanpa daemon GNS3 tambahan.
- **Jalur aktivasi di masa depan:** Jika pengguna memasang GNS3 Server lokal, modul integrasi dapat ditambahkan di belakang opt-in setting dengan validasi versi API dan binding `127.0.0.1` saja.
