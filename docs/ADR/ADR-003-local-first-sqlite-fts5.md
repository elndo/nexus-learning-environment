# ADR-003: Local-First SQLite + FTS5 & Repository/Service Layer

- **Status:** Accepted (2026-12-22)
- **Context:** Perangkat target memiliki Intel Core i3-1115G4 (4 logical threads) dan baseline RAM 8 GB, serta 123,1 GB ruang kosong pada drive `C:`. Menjalankan PostgreSQL/Docker Desktop akan menghabiskan RAM dan mengurangi ruang untuk VM lab (Ubuntu Server & MikroTik CHR).
- **Decision:** Gunakan SQLite `3.45.3` dengan ekstensi **FTS5** (telah terverifikasi tersedia) di `data/nexus.db`, diakses melalui SQLAlchemy 2.x + Repository/Service layer + migrasi Alembic.
- **Consequences:** Footprint RAM sangat kecil, zero external DB service, backup/restore sederhana dan deterministik, serta tetap siap migrasi ke DBMS lain bila kelak dibutuhkan.
