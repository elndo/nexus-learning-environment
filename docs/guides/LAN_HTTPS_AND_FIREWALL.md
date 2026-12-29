# Panduan Akses LAN, Local HTTPS (`mkcert`), dan Windows Firewall — NEXUS

> **Prinsip Default:** NEXUS hanya berjalan pada `127.0.0.1` (localhost). Jangan mengekspos NEXUS ke internet publik atau mengaktifkan port forwarding pada router.

## 1. Mengapa Akses Mobile Membutuhkan Local HTTPS?
- Browser menganggap `http://localhost` sebagai *secure context*, tetapi menganggap `http://192.168.x.x` (IP LAN) sebagai *insecure context*.
- Untuk menginstal NEXUS sebagai **PWA** dan menjalankan **Service Worker** di smartphone/tablet melalui Wi-Fi lokal yang tepercaya, diperlukan sertifikat TLS lokal (misalnya menggunakan `mkcert`).

## 2. Langkah Persiapan Local HTTPS (Opt-In dengan `mkcert`)
1. Pasang `mkcert` secara sadar pada Windows 11 (contoh: `winget install FiloSottile.mkcert`).
2. Buat local CA (hanya jika Anda menyetujui pemasangan root CA lokal di mesin ini):
   ```powershell
   mkcert -install
   ```
3. Buat sertifikat untuk host lokal dan IP LAN laptop Anda (contoh `192.168.1.50`):
   ```powershell
   mkdir certs
   mkcert -cert-file certs/nexus-lan.pem -key-file certs/nexus-lan-key.pem localhost 127.0.0.1 192.168.1.50
   ```
4. Untuk menginstal PWA di smartphone/tablet pada LAN yang sama, salin file `rootCA.pem` (`mkcert -CAROOT`) secara manual ke perangkat mobile dan aktifkan kepercayaan sertifikat CA di pengaturan sistem perangkat tersebut.

## 3. Aturan Windows Defender Firewall (Jaringan Private Saja)
Buka port hanya untuk profil jaringan **Private** dan hapus aturan setelah selesai bila tidak digunakan:

```powershell
# Tambah aturan inbound hanya untuk profil Private (contoh port 8000 & 4173)
New-NetFirewallRule -DisplayName "NEXUS Local LAN (Private)" -Direction Inbound -Protocol TCP -LocalPort 8000,4173 -Action Allow -Profile Private

# Hapus aturan bila tidak lagi digunakan
Remove-NetFirewallRule -DisplayName "NEXUS Local LAN (Private)"
```

## 4. Menjalankan Mode LAN Opt-In
Gunakan skrip `scripts/start-lan-optin.ps1` dengan IP LAN yang eksplisit dan `NEXUS_SECURE_COOKIES=true` ketika TLS aktif. Pastikan `NEXUS_ALLOWED_ORIGINS` hanya mencantumkan origin LAN Anda (jangan gunakan `*`).
