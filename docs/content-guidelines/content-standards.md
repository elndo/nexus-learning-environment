# Standar Konten, Lab, dan Soal — NEXUS

## Siklus Hidup Konten
`Draft → In Review → Verified → Published → Deprecated`

Setiap konten yang dipublikasikan wajib memiliki `owner`, `version`, `source`, `review_date`, `license`, `tested_status`, dan riwayat perubahan (`content_versions`).

## Standar Setiap Lesson
1. Judul, ringkasan, domain, level, estimasi waktu, prasyarat.
2. Learning objectives yang terukur.
3. Penjelasan konsep dari dasar ke penerapan (Bahasa Indonesia + technical English).
4. Glosarium istilah Indonesia–Inggris.
5. Real-world context dan contoh penggunaan.
6. Visual relevan (diagram orisinal / screenshot asli berlabel).
7. Contoh command/konfigurasi beserta penjelasan bagian penting.
8. Expected output dan cara validasi hasil.
9. Troubleshooting (gejala, penyebab umum, diagnosis, perbaikan).
10. Latihan praktik, knowledge check, rangkuman, dan sumber referensi.

## Standar Setiap Lab
1. Lab ID, judul, domain, level, estimasi waktu, objective mapping.
2. Learning outcomes, prerequisites, dan software/version requirements.
3. Topologi, tabel alamat IP/subnet, peran perangkat, dan trust boundary.
4. File awal/konfigurasi, instruksi setup, langkah praktikum.
5. Expected state/output pada tiap checkpoint.
6. Verification commands, troubleshooting guide, dan reset/cleanup steps.
7. Evidence checklist dan assessment rubric.
8. **Safety note wajib:** scope, isolasi jaringan, dan larangan keras terhadap target publik/pihak ketiga.

## Standar Soal (Question Bank)
- **Original only:** dilarang menyalin *exam dump* atau bank soal berhak cipta.
- Bahasa pertanyaan mengikuti bahasa ujian sertifikasi target; penjelasan boleh berbahasa Indonesia.
- Wajib menyertakan: kunci jawaban, penjelasan mengapa jawaban benar, alasan opsi pengecoh salah, difficulty, objective mapping, referensi, versi, dan status review.
- Jangan mengklaim soal sebagai soal resmi vendor.

## Keamanan Konten Cybersecurity
- Semua praktik ofensif / Red Team harus dibatasi secara eksplisit pada lingkungan lab terisolasi dengan target yang sengaja rentan dan diotorisasi (mis. OWASP Juice Shop, WebGoat, DVWA pada host/VM lokal terisolasi).
- Setiap lab keamanan mewajibkan konfirmasi *safety acknowledgement* sebelum dimulai.
