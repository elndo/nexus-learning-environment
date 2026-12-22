# ADR-005: Default Localhost Binding, LAN Access & Local HTTPS for PWA

- **Status:** Accepted (2026-12-22)
- **Context:** Service Worker dan installable PWA membutuhkan *secure context* (`http://localhost` atau `https://`). Akses melalui IP LAN (`http://192.168.x.x`) dianggap *insecure context* oleh browser mobile sehingga PWA & Service Worker tidak aktif penuh.
- **Decision:**
  - Default bind backend dan dev server hanya ke `127.0.0.1` (`localhost`).
  - Eksposur LAN bersifat **opt-in eksplisit** melalui konfigurasi startup dan dokumentasi Windows Firewall.
  - Eksposur internet publik dan port forwarding router **dinonaktifkan secara default**.
  - Pada Phase 7, sediakan dokumentasi dan skrip persiapan Local HTTPS (`mkcert` CA lokal). Instalasi sertifikat root CA ke sistem operasi **hanya** boleh dilakukan setelah persetujuan eksplisit pengguna.
- **Consequences:** Keamanan default terjaga tanpa mengorbankan kapabilitas mobile LAN dan PWA.
