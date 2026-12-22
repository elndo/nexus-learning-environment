# ADR-001: Workspace Layout & Spec File Preservation

- **Status:** Accepted (2026-12-22)
- **Context:** Spesifikasi menyarankan path contoh `D:\Projects\NEXUS\`, sedangkan workspace aktif pengguna berada di `c:\Users\nando\NEXUS\` dan sudah berisi `NEXUS_Master_Project_Specification_for_Antigravity.docx`.
- **Decision:** Gunakan `c:\Users\nando\NEXUS\` sebagai root monorepo (`apps/frontend`, `apps/backend`, `docs`, `references`, `assets`, `data`, `tests`, `scripts`, `backups`). Pertahankan file `.docx` asli utuh di root tanpa memindahkan atau menimpanya, dan simpan salinan terstruktur Markdown di `docs/MASTER_PROJECT_SPECIFICATION.md`.
- **Consequences:** Tidak ada perubahan destruktif pada file pengguna; seluruh referensi dokumen tetap valid.
