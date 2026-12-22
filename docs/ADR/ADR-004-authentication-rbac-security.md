# ADR-004: Authentication, Session Security, CSRF, & Backend RBAC

- **Status:** Accepted (2026-12-22)
- **Context:** Aplikasi memerlukan kontrol akses untuk 3 peran (`learner`, `editor`, `admin`) dan wajib mematuhi standar web security (tidak menyimpan auth token di `localStorage`/`sessionStorage`, perlindungan CSRF, password hashing modern, perlindungan upload & XSS).
- **Decision:**
  - Gunakan **server-side opaque sessions** di tabel database (`user_sessions`) dengan token acak CSPRNG (disimpan sebagai hash SHA-256 di DB) yang dikirim melalui cookie `HttpOnly`, `SameSite=Lax` (prefix `__Host-` + flag `Secure` ketika berjalan di HTTPS LAN; catatan `TODO(security)` jelas untuk `http://localhost` development lokal yang tidak memiliki TLS).
  - Terapkan **CSRF protection** (Double-Submit / Synchronizer Token) pada seluruh endpoint state-changing (`POST`, `PUT`, `PATCH`, `DELETE`), termasuk login, logout, upload, dan perubahan profil.
  - Password hashing menggunakan **Argon2** (`argon2-cffi` / `pwdlib`) dengan salt unik per pengguna; minimal 10–12 karakter tanpa batasan tipe karakter kaku.
  - Backend RBAC & ownership check diterapkan di setiap endpoint dan service layer — UI hanya menyembunyikan tombol sebagai kenyamanan UX.
  - Rate limiting sederhana berbasis IP/akun pada endpoint autentikasi dan upload.
  - Secret aplikasi diambil dari environment variable atau file lokal gitignored (`data/.secret`), tidak pernah hardcoded.
  - TODO(security): MFA/TOTP dan OAuth tidak diimplementasikan pada MVP lokal single-host; dapat ditambahkan pada iterasi lanjutan bila NEXUS diperluas ke lingkungan multi-user jaringan.
- **Consequences:** Kebal terhadap pencurian token via XSS, mendukung pencabutan sesi instan saat logout/deaktivasi, serta aman untuk lingkungan local-first.
