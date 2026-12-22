# ADR-002: Node.js v24, `npm.cmd`, & `OPENSSL_CONF` Mitigation

- **Status:** Accepted (2026-12-22)
- **Context:** Audit environment menemukan:
  1. PowerShell `ExecutionPolicy` bernilai `Undefined`, sehingga `npm.ps1` diblokir oleh Windows.
  2. Environment variable `OPENSSL_CONF=C:\xampp\apache\conf\openssl.cnf` menyebabkan `node.exe` gagal inisialisasi OpenSSL di lingkungan kerja ini.
  3. Node.js yang terinstal adalah `v24.18.0` (lebih baru dari rilis LTS yang umum).
- **Decision:** Jangan mengubah ExecutionPolicy atau environment variable global Windows. Selalu gunakan `npm.cmd` (melalui `scripts/npm-nexus.cmd` atau clearing `$env:OPENSSL_CONF = ""` di scope proses). Verifikasi kompatibilitas paket Vite/Vitest/Playwright pada Node v24 di Phase 1.
- **Consequences:** Toolchain Node/npm berjalan stabil (`npm 11.16.0`) tanpa dampak samping ke aplikasi Windows lain (seperti XAMPP).
