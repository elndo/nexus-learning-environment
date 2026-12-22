# NEXUS — Master Project Specification (Markdown Baseline)

> Salinan terstruktur dari [NEXUS_Master_Project_Specification_for_Antigravity.docx](file:///c:/Users/nando/NEXUS/NEXUS_Master_Project_Specification_for_Antigravity.docx) (Version 1.0 • 22 Desember 2026). File `.docx` asli tetap menjadi rujukan induk utama (*source of truth*).

## 1. Ringkasan Produk
- **Nama produk:** NEXUS — Network Engineering & Cybersecurity Learning Environment
- **Pengguna:** Self-learner dan career/job-oriented learner
- **Bahasa:** Penjelasan Bahasa Indonesia + technical English; bahasa soal mengikuti bahasa ujian sertifikasi target
- **Platform:** Local-first Windows 11; browser laptop dan perangkat mobile/tablet pada jaringan lokal (LAN)
- **Hosting:** Tidak membutuhkan hosting cloud untuk MVP
- **Integrasi:** Awal melalui instruksi, file import/export, dan evidence; integrasi mendalam bertahap
- **Cybersecurity:** Fondasi seimbang (Blue Team/defensive + Red Team terkontrol di lab terisolasi)
- **Konten:** Admin/editor, versioning, referensi sumber, status verifikasi (`Draft → In Review → Verified → Published → Deprecated`)
- **Visual:** Aset asli/berlisensi, screenshot nyata, diagram orisinal yang diberi label

## 2. Non-goals & Batasan
- MVP bukan platform cloud multi-tenant.
- Browser tidak mengendalikan sembarang aplikasi desktop secara langsung.
- Tidak menjalankan arbitrary shell command dari browser.
- Tidak melakukan pemindaian, eksploitasi, atau pengujian terhadap jaringan publik atau sistem pihak ketiga.
- Tidak mengklaim soal latihan sebagai soal resmi vendor (Cisco, MikroTik, CompTIA, dll.).
- Tidak mengklaim konten, sertifikasi, atau screenshot sudah diverifikasi sebelum benar-benar diperiksa.

## 3. Profil Perangkat Target
- Windows 11, Intel Core i3-1115G4 (2 core / 4 thread), RAM 8 GB, Intel UHD Graphics, ~477 GB SSD (~150 GB baseline; audit aktual 2026-12-22: **123,1 GB kosong**), VMware Workstation Pro.
- Implikasi: jalankan frontend/backend langsung di host Windows, hindari Docker Desktop sebagai prasyarat, eksekusi build/test sekuensial, kelola ukuran aset & backup.

## 4. Peran Pengguna & Modul Produk
- **Peran:** Learner, Content Author / Editor, Administrator.
- **Modul inti (15 modul):** Dashboard, Learning Paths, Learning Center (course/module/lesson/glossary/notes/bookmarks/search), Network Engineering, Linux & Infrastructure, Cybersecurity Center, Certification Center, Question Bank, Exam Engine, Lab Center, Career Simulation, Skill Matrix, Resource Library, Content Administration, Backup & Restore, Settings.

## 5. Kurikulum & Career Paths
- **Core Foundation:** IT, TCP/IP, Troubleshooting.
- **Track 1 — Network Engineering:** Fundamentals, IPv4/IPv6 & subnetting/VLSM, Switching (VLAN/trunk/STP/EtherChannel), Routing (static/OSPF), Services (DHCP/DNS/NAT/NTP/SNMP/syslog/QoS), Security (ACL/VPN), Wireless, Operations, Advanced.
- **Track 2 — Linux & IT Infrastructure:** Shell, filesystem, users/permissions/ACL, systemd/processes/packages, storage/LVM, networking/SSH/firewall, logs/journald/monitoring, Bash/cron/Git/Python automation, hardening.
- **Track 3 — Cybersecurity:** Fundamentals (CIA/risk/GRC), Network security, Blue Team/SOC/SIEM/IR, Vulnerability management, Web security (OWASP), Red Team fundamentals (hanya lab terisolasi), Forensics, Threat Intel & MITRE ATT&CK.
- **Career Paths:** Network Engineer / NOC, IT Infrastructure, SOC / Blue Team, Web Security.
- **Sertifikasi:** Cisco CCNA (`200-301 v1.1` & `v2.0` — wajib verifikasi transisi Februari 2027), MikroTik MTCNA, CompTIA Network+, CompTIA Security+, Linux tracks.

## 6. Standar Konten
- **Lesson wajib berisi:** judul/ringkasan/level/durasi/prasyarat, learning objectives, penjelasan konsep, glosarium Indonesia–Inggris, real-world context, visual/diagram, command/config examples, expected output, troubleshooting, praktik/knowledge check/rangkuman/sumber.
- **Lab wajib berisi:** Lab ID, judul, domain, level, durasi, objective mapping, learning outcomes/prereqs/software version, topologi/IP/trust boundary, file awal/setup/langkah, expected output checkpoint, verification commands/troubleshooting/reset, evidence checklist & rubric, safety note (scope/isolation).
- **Soal wajib berisi:** soal original multi-tipe, jawaban, pembahasan jawaban benar + alasan opsi salah, difficulty, objective mapping, referensi, versi konten, review status.

## 7. Arsitektur Teknis & Port Baseline
- Frontend: React + TypeScript + Vite + Tailwind CSS + UI components + React Router + React Flow + Recharts
- Backend: Python FastAPI + SQLAlchemy 2.x + Pydantic + Alembic
- Database: SQLite + FTS5
- Testing: Pytest, Vitest, RTL, Playwright
- Offline: PWA + Service Worker + explicit offline content packs
- Port: `5173` (Vite dev), `8000` (FastAPI localhost default), `8765` (opsional helper — di luar MVP)
- Local HTTPS (mis. `mkcert`) diperlukan untuk installable PWA pada IP LAN mobile.

## 8. Roadmap Phase 0–7
0. Foundation (Audit, docs, ADR, schema draft, source registry, repo)
1. Frontend Foundation (Design system, responsive layout, nav, pages w/ labeled representative data)
2. Backend & Database (FastAPI, SQLAlchemy, SQLite, Alembic, auth, RBAC, persistence)
3. Learning & Assessment Engine (Lessons, FTS5, progress/notes/bookmarks, question bank, timed exam snapshots)
4. Virtual Lab Center (Catalog, topology, files, configs, evidence upload, checklist, rubric)
5. Cybersecurity Center (Blue Team, SOC, SIEM/log triage, IR, MITRE ATT&CK, Web Sec, isolated Red Team)
6. Career Simulation & Analytics (NOC/NE/Infra/SOC tickets, SLA, skill matrix, admin governance, PCAP/Nmap XML parsers, GNS3 evaluation)
7. Integration, Offline & Final QA (PWA, offline packs, local HTTPS plan, backup/restore, security/a11y/responsive/E2E QA)
