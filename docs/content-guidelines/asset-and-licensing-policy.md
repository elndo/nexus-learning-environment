# Asset, Media, and Licensing Policy — NEXUS

## Sumber Visual yang Diperbolehkan
1. **Screenshot asli** dari aplikasi NEXUS yang benar-benar dijalankan atau perangkat lunak lab milik pengguna (versi dan konteks wajib dicatat).
2. **Dokumentasi dan media resmi vendor** hanya jika ketentuan penggunaan mengizinkan.
3. **Aset Creative Commons atau public domain** dengan lisensi dan atribusi yang jelas.
4. **Diagram orisinal** (SVG/React Flow) untuk topologi, arsitektur, alur paket, dan konsep teknis yang diberi label jelas sebagai diagram konseptual.

## Larangan Tegas
- Dilarang mengambil gambar dari Google Images tanpa memverifikasi sumber dan lisensi asli.
- Dilarang membuat screenshot palsu atau memodifikasi output agar seolah-olah berasal dari software nyata.
- Dilarang menghapus watermark, atribusi, atau informasi lisensi.
- Jika screenshot nyata belum tersedia, tampilkan placeholder jujur bertuliskan **"Screenshot belum tersedia"** dan catat di backlog.

## Metadata Minimum Setiap Aset
Setiap file media yang disimpan di `assets/` dan dicatat di `media_assets` wajib memiliki:
- `asset_id` (unik dan stabil)
- `title` / `description`
- `source_url` / `publisher`
- `license` / `attribution`
- `date_accessed`
- `alt_text` (faktual & deskriptif untuk aksesibilitas)
- `local_path` & `sha256_checksum`
- `related_content`
- `verification_status` (`Verified` | `Needs Review` | `Rejected`)

## Pengelolaan Ruang Disk
Mengingat ruang kosong disk `C:` adalah ~123 GB pada saat audit awal:
- Utamakan SVG untuk diagram konseptual agar tajam dan sangat ringan.
- Gunakan kompresi WebP/PNG yang wajar untuk screenshot nyata.
- Hindari menyimpan file video besar atau ISO VM di dalam repository Git.
