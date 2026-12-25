"""Idempotent, password-free seed loader for NEXUS content and reference registry."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import REPO_ROOT
from app.db.fts import rebuild_fts_index
from app.security_curriculum import TOP10, make_top10_lesson, make_wstg_lesson
from app.security_labs import LABS as SECURITY_LAB_DEFINITIONS, build_lab as build_security_lab
from app.db.models import (
    CareerTicket,
    CertificationBlueprint,
    Course,
    Exam,
    ExamQuestion,
    Lab,
    LearningPath,
    Lesson,
    MediaAsset,
    Module,
    PathCourse,
    Question,
    QuestionBank,
    QuestionOption,
    Role,
    Skill,
    SourceReference,
)


def seed_roles(db: Session) -> None:
    defaults = {
        "learner": "Belajar, mengerjakan kuis/ujian, lab, dan mengelola progres pribadi.",
        "editor": "Membuat, mereview, dan mengelola versi konten pembelajaran.",
        "admin": "Mengelola pengguna, peran, backup/restore, audit log, dan publikasi.",
    }
    for name, desc in defaults.items():
        if not db.query(Role).filter(Role.name == name).first():
            db.add(Role(name=name, description=desc))
    db.commit()


def seed_sources_from_csv(db: Session) -> None:
    csv_path: Path = REPO_ROOT / "references" / "source-registry.csv"
    if not csv_path.exists():
        return
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key = (row.get("source_id") or "").strip()
            if not key:
                continue
            existing = db.query(SourceReference).filter(SourceReference.source_key == key).first()
            if existing is None:
                db.add(
                    SourceReference(
                        source_key=key,
                        category=row.get("category", ""),
                        publisher=row.get("publisher", ""),
                        title=row.get("title", ""),
                        url=row.get("url", ""),
                        version=row.get("version", "current"),
                        license=row.get("license", "Link only"),
                        last_checked=row.get("last_checked", ""),
                        next_review_date=row.get("next_review_date", ""),
                        status=row.get("status", "Baseline Listed"),
                        notes=row.get("notes", ""),
                    )
                )
    db.commit()


def seed_all(db: Session) -> dict[str, int]:
    seed_roles(db)
    seed_sources_from_csv(db)

    # Certifications (CCNA v1.1 & v2.0 separated and verified against Cisco Learning Network 2026-12-22)
    certs = [
        {
            "code": "CCNA-200-301-V11",
            "vendor": "Cisco",
            "title": "Cisco CCNA 200-301 v1.1",
            "version": "v1.1 (6 domains)",
            "effective_date": "Last date to test: 2027-02-02",
            "source_url": "https://learningnetwork.cisco.com/s/ccna-exam-topics",
            "verification_status": "Verified",
            "note": "Domains: Network Fundamentals (20%), Network Access (20%), IP Connectivity (25%), IP Services (10%), Security Fundamentals (15%), Automation & Programmability (10%). Checked 2026-12-22.",
            "status": "published",
        },
        {
            "code": "CCNA-200-301-V20",
            "vendor": "Cisco",
            "title": "Cisco CCNA 200-301 v2.0",
            "version": "v2.0 (5 domains)",
            "effective_date": "First date to test: 2027-02-03",
            "source_url": "https://learningnetwork.cisco.com/s/ccna-v2-exam-topics",
            "verification_status": "Verified",
            "note": "Domains: Network Infrastructure & Connectivity (25%), Switching & Network Access (25%), IP Routing (20%), Network Services & Security (20%), AI and Network Operations & Management (10%). Checked 2026-12-22.",
            "status": "published",
        },
        {
            "code": "MTCNA",
            "vendor": "MikroTik",
            "title": "MikroTik Certified Network Associate",
            "version": "Check latest RouterOS v7 outline",
            "effective_date": "Pending verification",
            "source_url": "https://cdn.mikrotik.com/web-assets/training/course_outlines/MTCNA_course_outline.pdf",
            "verification_status": "Needs Verification",
            "note": "Verifikasi versi RouterOS/CHR terhadap outline resmi MikroTik.",
            "status": "draft",
        },
        {
            "code": "COMPTIA-NETPLUS",
            "vendor": "CompTIA",
            "title": "CompTIA Network+",
            "version": "Verify latest exam code",
            "effective_date": "Pending verification",
            "source_url": "https://www.comptia.org/certifications/network",
            "verification_status": "Needs Verification",
            "note": "Catat kode ujian dan tanggal efektif resmi sebelum mapping soal aktif.",
            "status": "draft",
        },
        {
            "code": "COMPTIA-SECPLUS",
            "vendor": "CompTIA",
            "title": "CompTIA Security+",
            "version": "Verify latest exam code",
            "effective_date": "Pending verification",
            "source_url": "https://www.comptia.org/certifications/security",
            "verification_status": "Needs Verification",
            "note": "Gunakan hanya soal original yang dipetakan ke domain resmi.",
            "status": "draft",
        },
    ]
    for item in certs:
        if not db.query(CertificationBlueprint).filter(CertificationBlueprint.code == item["code"]).first():
            db.add(CertificationBlueprint(**item))
    db.commit()

    # Learning paths
    paths = [
        {
            "slug": "network-engineer-noc",
            "title": "Network Engineer / NOC",
            "career_track": "Network Operations & Engineering",
            "level": "Beginner",
            "estimated_hours": 64,
            "description": "Jalur terstruktur dari dasar TCP/IP, subnetting, VLAN/switching, routing OSPF, layanan jaringan, monitoring, hingga troubleshooting.",
            "outcome": "Mampu membaca topologi, mengonfigurasi perangkat lab, memantau jaringan, dan menangani gangguan sesuai SLA.",
            "status": "published",
        },
        {
            "slug": "it-infrastructure",
            "title": "IT Infrastructure & Linux",
            "career_track": "Systems & Infrastructure",
            "level": "Beginner",
            "estimated_hours": 52,
            "description": "Linux CLI, user & permission, systemd, storage, SSH/firewall, layanan server, monitoring, dan dasar otomasi.",
            "outcome": "Mampu mengelola server Ubuntu lokal, menganalisis log sistem, dan melakukan hardening dasar.",
            "status": "published",
        },
        {
            "slug": "soc-blue-team",
            "title": "SOC / Blue Team Analyst",
            "career_track": "Defensive Cybersecurity",
            "level": "Intermediate",
            "estimated_hours": 58,
            "description": "Security fundamentals, log analysis, konsep SIEM, alert triage, incident response (NIST SP 800-61r3), dan MITRE ATT&CK.",
            "outcome": "Mampu menganalisis alert keamanan, menyusun timeline insiden, dan menulis laporan triage.",
            "status": "published",
        },
        {
            "slug": "web-security",
            "title": "Web Security (Isolated Lab)",
            "career_track": "Application Security",
            "level": "Intermediate",
            "estimated_hours": 36,
            "description": "Dasar HTTP, autentikasi, kontrol akses, OWASP Top 10, dan pengujian terkendali hanya pada target lab lokal.",
            "outcome": "Mampu mengidentifikasi risiko aplikasi web dan merumuskan remediasi yang tepat dalam lingkungan legal.",
            "status": "published",
        },
    ]
    path_objs: dict[str, LearningPath] = {}
    for item in paths:
        obj = db.query(LearningPath).filter(LearningPath.slug == item["slug"]).first()
        if obj is None:
            obj = LearningPath(**item)
            db.add(obj)
            db.commit()
            db.refresh(obj)
        path_objs[item["slug"]] = obj

    # Courses
    courses = [
        {
            "slug": "networking-fundamentals",
            "title": "Networking Fundamentals & TCP/IP",
            "domain": "Network Engineering",
            "level": "Beginner",
            "estimated_hours": 20,
            "summary": "OSI & TCP/IP model, Ethernet, encapsulation, IPv4 addressing, subnetting, dan CIDR/VLSM.",
            "status": "verified",
            "paths": ["network-engineer-noc"],
        },
        {
            "slug": "switching-routing-basics",
            "title": "Switching, VLAN & Routing Basics",
            "domain": "Network Engineering",
            "level": "Intermediate",
            "estimated_hours": 24,
            "summary": "MAC learning, VLAN, 802.1Q trunk, inter-VLAN routing, STP/RSTP, static route, dan pengenalan OSPF.",
            "status": "verified",
            "paths": ["network-engineer-noc"],
        },
        {
            "slug": "linux-server-essentials",
            "title": "Linux Server Essentials (Ubuntu)",
            "domain": "Linux & Infrastructure",
            "level": "Beginner",
            "estimated_hours": 18,
            "summary": "Navigasi filesystem, hak akses, systemd, manajemen paket, IP/route/DNS, SSH, dan firewall UFW.",
            "status": "verified",
            "paths": ["it-infrastructure"],
        },
        {
            "slug": "cybersecurity-foundations",
            "title": "Cybersecurity & SOC Foundations",
            "domain": "Cybersecurity",
            "level": "Beginner",
            "estimated_hours": 22,
            "summary": "CIA triad, threat/risk, segmentasi jaringan, log triage, incident response lifecycle, dan MITRE ATT&CK.",
            "status": "verified",
            "paths": ["soc-blue-team", "web-security"],
        },
    ]
    course_objs: dict[str, Course] = {}
    for idx, c in enumerate(courses):
        obj = db.query(Course).filter(Course.slug == c["slug"]).first()
        if obj is None:
            obj = Course(
                slug=c["slug"],
                title=c["title"],
                domain=c["domain"],
                level=c["level"],
                estimated_hours=c["estimated_hours"],
                summary=c["summary"],
                status=c["status"],
            )
            db.add(obj)
            db.commit()
            db.refresh(obj)
        course_objs[c["slug"]] = obj
        for pslug in c["paths"]:
            pobj = path_objs[pslug]
            if not db.query(PathCourse).filter(PathCourse.path_id == pobj.id, PathCourse.course_id == obj.id).first():
                db.add(PathCourse(path_id=pobj.id, course_id=obj.id, sort_order=idx))
    db.commit()

    # Modules & Lessons (structured Phase 3 seed baseline)
    module_defs = [
        ("networking-fundamentals", "mod-tcpip", "TCP/IP & Encapsulation", "Fondasi model berlapis dan IPv4."),
        ("switching-routing-basics", "mod-vlan", "VLAN & Trunking", "Segmentasi Layer 2 dan IEEE 802.1Q."),
        ("linux-server-essentials", "mod-linux-ops", "Linux Operations & Networking", "CLI, systemd, SSH, dan log."),
        ("cybersecurity-foundations", "mod-soc-core", "Blue Team, SOC & IR", "CIA triad, alert triage, NIST 800-61r3, MITRE."),
    ]
    mod_objs: dict[str, Module] = {}
    for cslug, mslug, mtitle, msum in module_defs:
        cobj = course_objs[cslug]
        m = db.query(Module).filter(Module.course_id == cobj.id, Module.slug == mslug).first()
        if m is None:
            m = Module(course_id=cobj.id, slug=mslug, title=mtitle, summary=msum, sort_order=0)
            db.add(m)
            db.commit()
            db.refresh(m)
        mod_objs[mslug] = m

    lessons = [
        {
            "module": "mod-tcpip",
            "slug": "osi-tcpip-encapsulation",
            "title": "Model OSI, TCP/IP, dan Proses Encapsulation",
            "summary": "Memahami bagaimana data aplikasi dibungkus menjadi segment, packet, frame, dan bit.",
            "domain": "Network Engineering",
            "level": "Beginner",
            "estimated_minutes": 25,
            "diagram_kind": "osi-encapsulation",
            "prerequisites": ["Dasar sistem operasi Windows atau Linux"],
            "objectives": [
                "Menjelaskan fungsi tiap layer pada model TCP/IP dan pemetaannya terhadap OSI 7-layer.",
                "Mengidentifikasi PDU (Data, Segment, Packet, Frame, Bit).",
                "Menerapkan metode troubleshooting bottom-up secara sistematis.",
            ],
            "sections": [
                {
                    "id": "konsep-dasar",
                    "heading": "Mengapa Layered Model Penting?",
                    "paragraphs": [
                        "Model berlapis membagi komunikasi jaringan menjadi lapisan modular agar vendor berbeda dapat saling interoperabel dan gangguan lebih mudah diisolasi.",
                        "Saat data dikirim, setiap layer menambahkan header (encapsulation). Saat diterima, header dibuka kembali (decapsulation).",
                    ],
                },
                {
                    "id": "pdu-mapping",
                    "heading": "Pemetaan PDU & Perangkat",
                    "paragraphs": [
                        "TCP membentuk Segment, IP membentuk Packet, dan Ethernet membentuk Frame yang memuat MAC address sumber/tujuan serta FCS.",
                        "Switch Layer 2 meneruskan berdasarkan MAC table, sedangkan router seperti MikroTik CHR meneruskan berdasarkan routing table IP.",
                    ],
                },
            ],
            "glossary": [
                {"term": "Encapsulation", "indonesia": "Pembungkusan data", "definition": "Penambahan header/trailer protokol saat data turun melewati layer."},
                {"term": "PDU", "indonesia": "Unit data protokol", "definition": "Nama data di tiap layer: Data, Segment, Packet, Frame, Bit."},
                {"term": "Default Gateway", "indonesia": "Gerbang bawaan", "definition": "IP router tujuan untuk trafik di luar subnet lokal."},
            ],
            "real_world_context": "NOC Engineer memeriksa masalah akses server secara bottom-up: Link/Physical -> ARP/MAC -> IP/Routing -> TCP Port -> Aplikasi.",
            "commands": [
                {"title": "Cek interface & routing Ubuntu Server", "platform": "Ubuntu Server", "command": "ip -br addr show\nip route show", "explanation": "Memvalidasi status link, IP subnet, dan default gateway."},
                {"title": "Cek listening port TCP", "platform": "Ubuntu Server", "command": "ss -tlnp", "explanation": "Memastikan layanan TCP aktif pada port yang diharapkan."},
            ],
            "expected_output": "ens33    UP    10.10.20.10/24\ndefault via 10.10.20.1 dev ens33",
            "troubleshooting": [
                {"symptom": "Ping ke IP berhasil tetapi HTTP/SSH gagal", "cause": "Service mati atau firewall memblokir port.", "diagnosis": "Cek ss -tlnp dan ufw status.", "fix": "Aktifkan service atau izinkan port pada subnet lab terotorisasi."},
            ],
            "practice_prompt": "Tangkap satu ping ICMP dan satu koneksi TCP di Wireshark pada subnet lab terisolasi lalu amati tiap header.",
            "knowledge_check": [
                {
                    "id": "kc-osi-1",
                    "prompt": "PDU apa yang dibentuk di Internet Layer (Layer 3)?",
                    "options": [
                        {"id": "a", "text": "Segment", "isCorrect": False, "reason": "Segment dibentuk di Transport Layer."},
                        {"id": "b", "text": "Packet", "isCorrect": True, "reason": "Benar — Internet Layer membungkus data dengan header IP menjadi Packet."},
                        {"id": "c", "text": "Frame", "isCorrect": False, "reason": "Frame dibentuk di Data Link Layer."},
                        {"id": "d", "text": "Bit", "isCorrect": False, "reason": "Bit adalah sinyal pada Physical Layer."},
                    ],
                }
            ],
            "references": [
                {"label": "IETF RFC Editor", "url": "https://www.rfc-editor.org/"},
                {"label": "Wireshark Docs", "url": "https://www.wireshark.org/docs/"},
            ],
            "status": "verified",
        },
        {
            "module": "mod-vlan",
            "slug": "vlan-trunking-8021q",
            "title": "VLAN, Access Port, dan 802.1Q Trunking",
            "summary": "Segmentasi broadcast domain Layer 2 dan pengiriman banyak VLAN pada satu link trunk IEEE 802.1Q.",
            "domain": "Network Engineering",
            "level": "Intermediate",
            "estimated_minutes": 30,
            "diagram_kind": "vlan-trunk",
            "prerequisites": ["Model OSI, TCP/IP, dan Proses Encapsulation"],
            "objectives": [
                "Membedakan fungsi access port dan trunk port.",
                "Menjelaskan VLAN tagging 4-byte pada IEEE 802.1Q.",
                "Mendiagnosis mismatch allowed VLAN atau native VLAN.",
            ],
            "sections": [
                {
                    "id": "vlan-intro",
                    "heading": "Segmentasi Broadcast Domain",
                    "paragraphs": [
                        "VLAN membagi satu switch fisik menjadi beberapa domain broadcast terpisah sehingga trafik dan kontrol akses lebih rapi.",
                        "Trunk 802.1Q membawa banyak VLAN antar switch atau router dengan menyisipkan tag VLAN ID.",
                    ],
                }
            ],
            "glossary": [
                {"term": "IEEE 802.1Q", "indonesia": "Standar VLAN tagging", "definition": "Protokol penambahan tag 4-byte untuk identifikasi VLAN pada link trunk."},
                {"term": "Native VLAN", "indonesia": "VLAN tanpa tag", "definition": "VLAN yang frame-nya tidak ditandai pada trunk port."},
            ],
            "real_world_context": "Topologi kampus memisahkan Staff (VLAN 10), Lab (VLAN 20), dan Management (VLAN 99) di atas link trunk.",
            "commands": [
                {"title": "Verifikasi VLAN & trunk", "platform": "Cisco IOS (Packet Tracer 8.2.2)", "command": "show vlan brief\nshow interfaces trunk", "explanation": "Memeriksa keanggotaan port dan VLAN yang diizinkan di trunk."},
            ],
            "expected_output": "Gig0/1      on           802.1q         trunking      99",
            "troubleshooting": [
                {"symptom": "VLAN 10 antar switch tidak terhubung", "cause": "VLAN belum ada atau tidak diizinkan pada trunk.", "diagnosis": "Cek show vlan brief dan show interfaces trunk di kedua switch.", "fix": "Buat VLAN 10 dan tambahkan ke allowed VLAN."},
            ],
            "practice_prompt": "Buat topologi 2 switch + 4 PC pada Packet Tracer 8.2.2 dengan VLAN 10 dan 20 melalui link trunk 802.1Q.",
            "knowledge_check": [
                {
                    "id": "kc-vlan-1",
                    "prompt": "Port mana yang membawa banyak VLAN antar dua switch?",
                    "options": [
                        {"id": "a", "text": "Access port", "isCorrect": False, "reason": "Access port hanya untuk satu VLAN data ke endpoint."},
                        {"id": "b", "text": "Trunk port (802.1Q)", "isCorrect": True, "reason": "Benar — trunk port memakai tag 802.1Q untuk banyak VLAN."},
                    ],
                }
            ],
            "references": [{"label": "Cisco CCNA Topics", "url": "https://learningnetwork.cisco.com/s/ccna-exam-topics"}],
            "status": "verified",
        },
        {
            "module": "mod-linux-ops",
            "slug": "linux-systemd-logs-ssh",
            "title": "Linux Administration: systemd, journald, dan SSH Hardening",
            "summary": "Mengelola service server Ubuntu, membaca log sistem dengan journalctl, dan mengamankan akses SSH.",
            "domain": "Linux & Infrastructure",
            "level": "Beginner",
            "estimated_minutes": 30,
            "diagram_kind": "isolated-lab",
            "prerequisites": ["Dasar terminal Linux"],
            "objectives": [
                "Mengelola service menggunakan systemctl status/start/enable.",
                "Menganalisis log service menggunakan journalctl.",
                "Menerapkan hardening SSH dasar (key-only, non-root login).",
            ],
            "sections": [
                {
                    "id": "systemd-intro",
                    "heading": "Mengelola Layanan Server dengan systemd",
                    "paragraphs": [
                        "Ubuntu Server modern menggunakan systemd sebagai init system dan service manager. Gunakan systemctl untuk memantau status daemon dan journalctl untuk menelusuri log terpusat.",
                    ],
                }
            ],
            "glossary": [
                {"term": "systemd", "indonesia": "Manajer sistem & layanan", "definition": "Sistem init Linux yang mengatur unit service, timer, dan target boot."},
                {"term": "journald", "indonesia": "Layanan logging terstruktur", "definition": "Daemon pencatat log kernel & aplikasi yang dibaca dengan journalctl."},
            ],
            "real_world_context": "Saat server produksi gagal merespons SSH atau DNS, sysadmin memeriksa systemctl status dan journalctl sebelum mengubah konfigurasi.",
            "commands": [
                {"title": "Cek status service & log SSH", "platform": "Ubuntu Server", "command": "systemctl status ssh\njournalctl -u ssh -n 30 --no-pager", "explanation": "Menampilkan status aktif daemon dan 30 baris log terbaru."},
            ],
            "expected_output": "Active: active (running) since ...",
            "troubleshooting": [
                {"symptom": "SSH tidak dapat login setelah edit sshd_config", "cause": "Kesalahan sintaks atau PermitRootLogin/PasswordAuthentication salah.", "diagnosis": "Uji konfigurasi dengan sudo sshd -t.", "fix": "Perbaiki sintaks dan reload layanan ssh tanpa menutup sesi admin aktif."},
            ],
            "practice_prompt": "Pada VM Ubuntu terisolasi, aktifkan SSH key login dan verifikasi sudo sshd -t.",
            "knowledge_check": [
                {
                    "id": "kc-linux-1",
                    "prompt": "Perintah mana yang menguji sintaks /etc/ssh/sshd_config sebelum reload?",
                    "options": [
                        {"id": "a", "text": "sshd -t", "isCorrect": True, "reason": "Benar — flag -t menjalankan test mode sintaks konfigurasi."},
                        {"id": "b", "text": "ping -c 1 localhost", "isCorrect": False, "reason": "ping hanya menguji konektivitas ICMP."},
                    ],
                }
            ],
            "references": [{"label": "Ubuntu Server Docs", "url": "https://documentation.ubuntu.com/server/"}],
            "status": "verified",
        },
        {
            "module": "mod-soc-core",
            "slug": "soc-alert-triage-ir",
            "title": "SOC Alert Triage, MITRE ATT&CK & Incident Response",
            "summary": "Dasar triase alert keamanan, pemetaan taktik MITRE ATT&CK, dan siklus penanganan insiden NIST SP 800-61r3.",
            "domain": "Cybersecurity",
            "level": "Intermediate",
            "estimated_minutes": 35,
            "diagram_kind": "isolated-lab",
            "prerequisites": ["Dasar jaringan TCP/IP dan log Linux"],
            "objectives": [
                "Membedakan True Positive, False Positive, dan Benign True Positive.",
                "Memetakan pola percobaan login gagal berulang ke MITRE ATT&CK T1110.",
                "Menyusun langkah containment, eradication, recovery, dan lessons learned.",
            ],
            "sections": [
                {
                    "id": "triage-flow",
                    "heading": "Alur Alert Triage yang Terstruktur",
                    "paragraphs": [
                        "SOC Analyst tidak langsung memblokir IP atau mematikan server tanpa verifikasi konteks. Periksa sumber log, timestamp, aset target, reputasi/scope internal, dan indikator keberhasilan akses.",
                    ],
                }
            ],
            "glossary": [
                {"term": "Containment", "indonesia": "Pembendungan dampak", "definition": "Langkah membatasi penyebaran insiden sambil menjaga bukti audit."},
                {"term": "IOC", "indonesia": "Indikator Kompromi", "definition": "Artefak teknis seperti IP, hash file, domain, atau pola log yang mengindikasikan aktivitas berbahaya."},
            ],
            "real_world_context": "Alert 48 gagal login SSH dalam 2 menit harus dicek apakah diikuti Accepted password dari IP sumber yang sama sebelum menutup tiket.",
            "commands": [
                {"title": "Ringkas percobaan gagal SSH dari file log lokal", "platform": "Ubuntu Server", "command": "grep 'Failed password' /var/log/auth.log | head -n 10", "explanation": "Meninjau contoh entri gagal autentikasi secara aman (read-only)."},
            ],
            "expected_output": "Failed password for invalid user admin from 203.0.113.45 port 52411 ssh2",
            "troubleshooting": [
                {"symptom": "File /var/log/auth.log kosong atau tidak ditemukan", "cause": "Distribusi menggunakan journald tanpa rsyslog.", "diagnosis": "Cek journalctl -u ssh.", "fix": "Gunakan journalctl sebagai sumber analisis utama."},
            ],
            "practice_prompt": "Kerjakan LAB-SEC-001 dan tiket SOC-2088 menggunakan dataset sintetis aman RFC 5737.",
            "knowledge_check": [
                {
                    "id": "kc-soc-1",
                    "prompt": "Teknik MITRE ATT&CK mana yang paling relevan untuk percobaan brute-force SSH berulang?",
                    "options": [
                        {"id": "a", "text": "T1110 (Brute Force)", "isCorrect": True, "reason": "Benar — T1110 berada pada taktik Credential Access."},
                        {"id": "b", "text": "T1046 (Network Service Discovery)", "isCorrect": False, "reason": "T1046 terkait pemindaian port/layanan."},
                    ],
                }
            ],
            "references": [
                {"label": "MITRE ATT&CK", "url": "https://attack.mitre.org/"},
                {"label": "NIST SP 800-61 Rev. 3", "url": "https://csrc.nist.gov/pubs/sp/800/61/r3/final"},
            ],
            "status": "verified",
        },
    ]

    for idx, ld in enumerate(lessons):
        if not db.query(Lesson).filter(Lesson.slug == ld["slug"]).first():
            db.add(
                Lesson(
                    module_id=mod_objs[ld["module"]].id,
                    slug=ld["slug"],
                    title=ld["title"],
                    summary=ld["summary"],
                    domain=ld["domain"],
                    level=ld["level"],
                    estimated_minutes=ld["estimated_minutes"],
                    diagram_kind=ld["diagram_kind"],
                    prerequisites_json=json.dumps(ld["prerequisites"], ensure_ascii=False),
                    objectives_json=json.dumps(ld["objectives"], ensure_ascii=False),
                    sections_json=json.dumps(ld["sections"], ensure_ascii=False),
                    glossary_json=json.dumps(ld["glossary"], ensure_ascii=False),
                    real_world_context=ld["real_world_context"],
                    commands_json=json.dumps(ld["commands"], ensure_ascii=False),
                    expected_output=ld["expected_output"],
                    troubleshooting_json=json.dumps(ld["troubleshooting"], ensure_ascii=False),
                    practice_prompt=ld["practice_prompt"],
                    knowledge_check_json=json.dumps(ld["knowledge_check"], ensure_ascii=False),
                    references_json=json.dumps(ld["references"], ensure_ascii=False),
                    status=ld["status"],
                    sort_order=idx,
                )
            )
    db.commit()

    # OWASP curriculum is stored in the existing searchable, progress-enabled lesson catalog.
    # Idempotent inserts preserve learner progress and any locally edited lesson.
    ow_module = db.query(Module).filter(Module.course_id == course_objs["cybersecurity-foundations"].id, Module.slug == "mod-owasp-web").first()
    if ow_module is None:
        ow_module = Module(course_id=course_objs["cybersecurity-foundations"].id, slug="mod-owasp-web", title="OWASP Top 10 & WSTG", summary="Web risk awareness and authorized local testing.", sort_order=1)
        db.add(ow_module)
        db.commit()
        db.refresh(ow_module)
    curriculum = [make_top10_lesson(*item) for item in TOP10] + [make_wstg_lesson()]
    for order, item in enumerate(curriculum):
        if db.query(Lesson).filter(Lesson.slug == item["slug"]).first():
            continue
        db.add(Lesson(
            module_id=ow_module.id,
            slug=item["slug"],
            title=item["title"],
            summary=item["summary"],
            domain="Cybersecurity",
            level="Intermediate",
            estimated_minutes=20,
            prerequisites_json=json.dumps(item["prerequisites"], ensure_ascii=False),
            objectives_json=json.dumps(item["objectives"], ensure_ascii=False),
            sections_json=json.dumps(item["sections"], ensure_ascii=False),
            practice_prompt=item["practice_prompt"],
            knowledge_check_json=json.dumps(item["knowledge_check"], ensure_ascii=False),
            references_json=json.dumps(item["references"], ensure_ascii=False),
            status="verified",
            version="2025-v1",
            sort_order=order,
        ))
    db.commit()

    # Question Bank & Original Practice Questions
    bank = db.query(QuestionBank).filter(QuestionBank.slug == "nexus-core-practice").first()
    if bank is None:
        bank = QuestionBank(
            slug="nexus-core-practice",
            title="NEXUS Core Practice Bank (Original)",
            domain="Mixed",
            certification_code="NEXUS-CORE",
            status="published",
        )
        db.add(bank)
        db.commit()
        db.refresh(bank)

    qdefs = [
        {
            "code": "Q-NET-001",
            "objective_code": "NET-1.2",
            "difficulty": "Beginner",
            "prompt": "Which subnet mask provides 62 usable host IPv4 addresses in a single subnet?",
            "explanation_correct": "Prefix /26 menyisakan 6 host bit: 2^6 - 2 = 62 alamat host usable (mask 255.255.255.192).",
            "reference_note": "RFC 4632 CIDR — soal original NEXUS.",
            "options": [
                ("A", "255.255.255.128 (/25)", False, "/25 menyediakan 126 host usable."),
                ("B", "255.255.255.192 (/26)", True, ""),
                ("C", "255.255.255.224 (/27)", False, "/27 hanya menyediakan 30 host usable."),
                ("D", "255.255.255.240 (/28)", False, "/28 hanya menyediakan 14 host usable."),
            ],
        },
        {
            "code": "Q-NET-002",
            "objective_code": "NET-2.1",
            "difficulty": "Intermediate",
            "prompt": "What is the primary function of IEEE 802.1Q on a switch-to-switch trunk link?",
            "explanation_correct": "IEEE 802.1Q menambahkan tag 4-byte pada header Ethernet frame untuk identifikasi VLAN ID pada link trunk.",
            "reference_note": "Original NEXUS practice question.",
            "options": [
                ("A", "Encrypting management SSH traffic", False, "Enkripsi manajemen adalah fungsi SSH/TLS."),
                ("B", "Preventing Layer 2 loops automatically", False, "Pencegahan loop L2 adalah tugas STP/RSTP."),
                ("C", "Inserting a VLAN tag so multiple VLANs share one link", True, ""),
                ("D", "Assigning dynamic IPv4 addresses to hosts", False, "Pengalamatan IP dinamis adalah tugas DHCP."),
            ],
        },
        {
            "code": "Q-LNX-001",
            "objective_code": "LNX-1.1",
            "difficulty": "Beginner",
            "prompt": "Which command checks OpenSSH server configuration syntax before reloading the service on Ubuntu?",
            "explanation_correct": "Perintah sshd -t memvalidasi file konfigurasi sshd_config tanpa mengganggu koneksi aktif.",
            "reference_note": "Ubuntu Server OpenSSH docs — original NEXUS question.",
            "options": [
                ("A", "sshd -t", True, ""),
                ("B", "systemctl mask ssh", False, "mask menonaktifkan unit service secara penuh."),
                ("C", "ip route flush all", False, "Menghapus seluruh tabel routing."),
                ("D", "chmod 777 /etc/ssh/sshd_config", False, "Sangat tidak aman dan bukan perintah validasi."),
            ],
        },
        {
            "code": "Q-SEC-001",
            "objective_code": "SEC-3.1",
            "difficulty": "Beginner",
            "prompt": "Which incident response phase focuses on limiting the blast radius of an active compromise?",
            "explanation_correct": "Containment membatasi dampak dan penyebaran insiden sambil mempertahankan bukti.",
            "reference_note": "NIST SP 800-61 — original NEXUS question.",
            "options": [
                ("A", "Containment", True, ""),
                ("B", "Preparation", False, "Preparation dilakukan sebelum insiden terjadi."),
                ("C", "Lessons Learned", False, "Evaluasi dilakukan setelah pemulihan selesai."),
                ("D", "Asset Discovery", False, "Inventarisasi bukan isolasi insiden aktif."),
            ],
        },
        {
            "code": "Q-SEC-002",
            "objective_code": "SEC-2.4",
            "difficulty": "Intermediate",
            "prompt": "Which MITRE ATT&CK technique corresponds to repeated automated SSH password guessing attempts?",
            "explanation_correct": "T1110 (Brute Force) berada dalam taktik Credential Access untuk tebakan kredensial berulang.",
            "reference_note": "MITRE ATT&CK — original NEXUS question.",
            "options": [
                ("A", "T1046 — Network Service Discovery", False, "T1046 berkaitan dengan pemindaian layanan."),
                ("B", "T1110 — Brute Force", True, ""),
                ("C", "T1566 — Phishing", False, "Phishing menargetkan pengguna lewat pesan/tautan."),
                ("D", "T1486 — Data Encrypted for Impact", False, "T1486 merujuk pada ransomware."),
            ],
        },
        {
            "code": "Q-OWASP-A01",
            "objective_code": "SEC-WEB-A01",
            "difficulty": "Intermediate",
            "prompt": "Which check best validates object-level authorization in a local two-user fixture?",
            "explanation_correct": "Compare owner and non-owner requests for the same object at the server API and verify denial does not disclose protected data.",
            "reference_note": "OWASP Top 10:2025 A01; NEXUS local fixture only.",
            "options": [("A", "Hide the link in the frontend", False, "Client visibility is not server authorization."), ("B", "Compare owner and non-owner API decisions for the same object", True, "The server must enforce ownership."), ("C", "Use an unpredictable object ID only", False, "Opaque IDs do not replace authorization."), ("D", "Test a public website without permission", False, "Testing must stay in authorized scope.")],
        },
        {
            "code": "Q-OWASP-A05",
            "objective_code": "SEC-WEB-A05",
            "difficulty": "Intermediate",
            "prompt": "What is the safest way to demonstrate SQL injection defenses in NEXUS?",
            "explanation_correct": "Use the supplied static code-review fixture to compare query string construction with a parameterized API; do not send payloads to a live target.",
            "reference_note": "OWASP Top 10:2025 A05; local code fixture.",
            "options": [("A", "Send a payload to a public service", False, "External targets require explicit authorization and are out of scope."), ("B", "Review static unsafe and parameterized snippets", True, "This demonstrates the trust boundary without live exploitation."), ("C", "Disable database validation", False, "That removes a defense."), ("D", "Assume an error proves exploitable injection", False, "An error alone is not proof.")],
        },
        {
            "code": "Q-OWASP-A07",
            "objective_code": "SEC-WEB-A07",
            "difficulty": "Beginner",
            "prompt": "Which evidence is appropriate for an authentication tabletop lab?",
            "explanation_correct": "A synthetic state matrix can document expected and observed fixture behavior without using real credentials.",
            "reference_note": "OWASP Top 10:2025 A07; WSTG v4.2 Authentication Testing.",
            "options": [("A", "A learner's real password", False, "Real secrets must not be used as evidence."), ("B", "Synthetic fixture state matrix with no credential guessing", True, "It is scoped and privacy-safe."), ("C", "A brute-force run against a live login", False, "Not authorized by this lab."), ("D", "A screenshot without context", False, "Evidence needs source and expected behavior.")],
        },
        {
            "code": "Q-OWASP-A09",
            "objective_code": "SEC-BLUE-A09",
            "difficulty": "Intermediate",
            "prompt": "Does an alert from a synthetic failed-login burst prove account compromise?",
            "explanation_correct": "No. It is an investigative lead; corroborate with related events and preserve uncertainty in the triage decision.",
            "reference_note": "OWASP Top 10:2025 A09; NEXUS synthetic log dataset.",
            "options": [("A", "Yes, any alert proves compromise", False, "An alert is not a verified incident by itself."), ("B", "No, investigate correlated evidence and record confidence", True, "This avoids overclaiming from one signal."), ("C", "No, delete the event", False, "Preserve evidence and document analysis."), ("D", "Yes, if the IP looks unfamiliar", False, "Novelty alone is not confirmation.")],
        },
        {
            "code": "Q-WSTG-SCOPE",
            "objective_code": "SEC-WEB-WSTG",
            "difficulty": "Beginner",
            "prompt": "When can a WSTG checklist item be recorded as a security finding?",
            "explanation_correct": "Only after an authorized in-scope test produces recorded, reproducible evidence; selecting a checklist item is not a finding.",
            "reference_note": "OWASP WSTG v4.2; versioned test guidance.",
            "options": [("A", "As soon as the category is selected", False, "Selection is planning, not observation."), ("B", "After authorized test evidence and expected behavior are recorded", True, "Finding claims need evidence and scope."), ("C", "After trying any public target", False, "Public targets without permission are out of scope."), ("D", "When a tool reports a warning", False, "Tool output requires validation and context.")],
        },
    ]
    q_objs: list[Question] = []
    for qd in qdefs:
        q = db.query(Question).filter(Question.code == qd["code"]).first()
        if q is None:
            q = Question(
                bank_id=bank.id,
                code=qd["code"],
                objective_code=qd["objective_code"],
                difficulty=qd["difficulty"],
                prompt=qd["prompt"],
                explanation_correct=qd["explanation_correct"],
                reference_note=qd["reference_note"],
                status="verified",
            )
            db.add(q)
            db.commit()
            db.refresh(q)
            for idx, (label, text, is_correct, reason) in enumerate(qd["options"]):
                db.add(
                    QuestionOption(
                        question_id=q.id,
                        label=label,
                        text=text,
                        is_correct=is_correct,
                        distractor_reason=reason,
                        sort_order=idx,
                    )
                )
            db.commit()
            db.refresh(q)
        q_objs.append(q)

    exam = db.query(Exam).filter(Exam.slug == "nexus-foundations-mock").first()
    if exam is None:
        exam = Exam(
            slug="nexus-foundations-mock",
            title="NEXUS Foundations Mock Exam (Original)",
            description="Latihan berwaktu 15 menit mencakup Networking, Linux, dan Cybersecurity fundamentals.",
            duration_minutes=15,
            pass_score_percent=70,
            status="published",
        )
        db.add(exam)
        db.commit()
        db.refresh(exam)
    for idx, q in enumerate(q_objs):
        if not db.query(ExamQuestion).filter(ExamQuestion.exam_id == exam.id, ExamQuestion.question_id == q.id).first():
            db.add(ExamQuestion(exam_id=exam.id, question_id=q.id, sort_order=idx, points=1))
    db.commit()

    # Labs (Network, Linux, Wireshark/Nmap safe, Blue Team, Isolated Web Sec)
    lab_defs = [
        {
            "lab_code": "LAB-NET-001",
            "slug": "isolated-chr-ubuntu-baseline",
            "title": "Isolated Home Lab: MikroTik CHR + Ubuntu Server",
            "domain": "Network Engineering",
            "level": "Beginner",
            "estimated_minutes": 45,
            "summary": "Menyiapkan subnet privat terisolasi antara MikroTik CHR, Ubuntu Server VM, dan host Windows.",
            "prerequisites": ["VMware Workstation Pro", "Image Ubuntu Server & MikroTik CHR"],
            "software_requirements": ["VMware Workstation Pro", "MikroTik CHR (RouterOS v7)", "Ubuntu Server LTS", "Wireshark"],
            "diagram_kind": "isolated-lab",
            "ip_table": [
                {"device": "MikroTik CHR", "role": "Router / Firewall", "iface": "ether1 (WAN)", "ip": "DHCP (VMware NAT)", "notes": "Update terkontrol"},
                {"device": "MikroTik CHR", "role": "Gateway LAN Lab", "iface": "ether2 (LAN)", "ip": "10.10.20.1/24", "notes": "Gateway lab"},
                {"device": "Ubuntu Server VM", "role": "Service Host", "iface": "ens33", "ip": "10.10.20.10/24", "notes": "SSH/DNS/HTTP"},
                {"device": "Windows Host", "role": "Admin / Capture", "iface": "VMnet Lab", "ip": "10.10.20.100/24", "notes": "Winbox/Wireshark"},
            ],
            "trust_boundary": "Terisolasi pada VMware Host-Only / Custom LAN Segment.",
            "safety_note": "Semua ping, packet capture, dan uji koneksi hanya diizinkan pada subnet privat 10.10.20.0/24.",
            "steps": [
                {"title": "Pisahkan adapter NAT dan Host-Only", "detail": "Hubungkan ether1 ke VMware NAT, ether2 dan Ubuntu VM ke segmen privat.", "command": "", "expected": "Kedua VM berada di segmen Layer 2 privat yang sama."},
                {"title": "Konfigurasi IP Gateway CHR", "detail": "Tambahkan IP 10.10.20.1/24 pada ether2.", "command": "/ip address add address=10.10.20.1/24 interface=ether2 comment=\"NEXUS-Lab-LAN\"\n/ip address print", "expected": "Entry 10.10.20.1/24 aktif."},
                {"title": "Uji konektivitas dari Ubuntu VM", "detail": "Cek interface dan ping gateway.", "command": "ip -br addr\nping -c 3 10.10.20.1", "expected": "0% packet loss."},
            ],
            "troubleshooting": ["Pastikan kedua VM memakai VMnet yang sama.", "Periksa input chain firewall RouterOS."],
            "reset_steps": ["Gunakan snapshot VMware 'Clean Baseline' untuk kembali ke kondisi awal."],
            "checklist": ["Adapter NAT & privat terpisah", "Gateway CHR membalas ping", "Bukti output CLI diunggah"],
            "rubric": [
                {"criterion": "Isolasi jaringan & keamanan", "weightPercent": 30, "description": "Tidak mengekspos layanan ke jaringan publik."},
                {"criterion": "Akurasi konfigurasi IP", "weightPercent": 40, "description": "IP & gateway sesuai tabel."},
                {"criterion": "Kelengkapan evidence", "weightPercent": 30, "description": "Screenshot/output asli terlampir."},
            ],
            "mitre_techniques": [],
            "is_isolated_security_lab": False,
        },
        {
            "lab_code": "LAB-SEC-001",
            "slug": "soc-ssh-bruteforce-triage",
            "title": "Blue Team: Triage Log SSH Brute-Force",
            "domain": "Cybersecurity",
            "level": "Intermediate",
            "estimated_minutes": 35,
            "summary": "Analisis pasif sampel auth.log sintetis RFC 5737 untuk mengidentifikasi serangan brute-force dan langkah mitigasi.",
            "prerequisites": ["Dasar Linux CLI & log autentikasi"],
            "software_requirements": ["Browser NEXUS (dataset statis aman)"],
            "diagram_kind": "isolated-lab",
            "ip_table": [
                {"device": "Ubuntu Server (Simulasi)", "role": "Target Host", "iface": "log", "ip": "10.10.20.10", "notes": "Host lab"},
                {"device": "Source IP (Simulasi)", "role": "RFC 5737 TEST-NET", "iface": "log", "ip": "203.0.113.45", "notes": "IP dokumentasi aman"},
            ],
            "trust_boundary": "Dataset log sintetis statis; tidak ada koneksi atau trafik aktif.",
            "safety_note": "Lab defensif Blue Team. Dilarang melakukan brute-force terhadap sistem tanpa otorisasi.",
            "steps": [
                {"title": "Hitung Failed password per IP", "detail": "Identifikasi sumber utama percobaan gagal login.", "command": "grep 'Failed password' sample_auth.log | awk '{print $(NF-3)}' | sort | uniq -c", "expected": "203.0.113.45 menjadi sumber utama."},
                {"title": "Cek kompromi (Accepted login)", "detail": "Periksa apakah ada login sukses dari IP penyerang.", "command": "grep 'Accepted' sample_auth.log", "expected": "Hanya login publickey dari host admin 10.10.20.100."},
            ],
            "troubleshooting": ["Periksa format timestamp bila menggunakan journalctl."],
            "reset_steps": ["Dataset read-only; tidak perlu reset."],
            "checklist": ["IOC IP & user target tercatat", "Status kompromi diverifikasi", "Rencana hardening SSH ditulis"],
            "rubric": [
                {"criterion": "Ketepatan IOC", "weightPercent": 40, "description": "IP sumber & timeline tepat."},
                {"criterion": "Remediasi & hardening", "weightPercent": 60, "description": "Langkah containment & key-only SSH jelas."},
            ],
            "mitre_techniques": ["T1110", "T1078"],
            "is_isolated_security_lab": True,
        },
        {
            "lab_code": "LAB-SEC-002",
            "slug": "isolated-web-owasp-prep",
            "title": "Web Security: OWASP Top 10 di Lingkungan Terisolasi",
            "domain": "Cybersecurity",
            "level": "Intermediate",
            "estimated_minutes": 45,
            "summary": "Panduan pengujian kontrol akses dan validasi input pada target legal terisolasi (OWASP Juice Shop / WebGoat / DVWA).",
            "prerequisites": ["Dasar HTTP request/response & OWASP Top 10"],
            "software_requirements": ["Target lokal opsional: OWASP Juice Shop / WebGoat / DVWA", "Browser lokal"],
            "diagram_kind": "isolated-lab",
            "ip_table": [
                {"device": "Vulnerable App (Isolated)", "role": "Authorized Local Target", "iface": "Host-Only", "ip": "127.0.0.1 / 10.10.20.20", "notes": "Bind lokal saja"},
            ],
            "trust_boundary": "Target wajib berjalan di loopback atau Host-Only subnet terisolasi — dilarang diekspos ke LAN/Internet.",
            "safety_note": "Praktik ofensif terkendali HANYA pada target sengaja rentan milik sendiri. Dilarang menguji situs pihak ketiga.",
            "steps": [
                {"title": "Verifikasi isolasi target", "detail": "Pastikan target hanya listening di 127.0.0.1 atau subnet Host-Only.", "command": "ss -tlnp", "expected": "Tidak diekspos ke jaringan publik."},
                {"title": "Catat temuan & rekomendasi remediasi", "detail": "Dokumentasikan skenario risiko (mis. broken access control / XSS) beserta perbaikan server-side.", "command": "", "expected": "Laporan mencakup dampak, bukti, dan patch."},
            ],
            "troubleshooting": ["Hentikan container/VM target setelah sesi belajar selesai untuk menghemat RAM."],
            "reset_steps": ["Reset database/container target atau revert snapshot VM."],
            "checklist": ["Konfirmasi isolasi sebelum pengujian", "Temuan dipetakan ke OWASP Top 10", "Rekomendasi remediasi lengkap"],
            "rubric": [
                {"criterion": "Kepatuhan scope & isolasi", "weightPercent": 35, "description": "Hanya menargetkan lab lokal terisolasi."},
                {"criterion": "Analisis risiko & remediasi", "weightPercent": 65, "description": "Mitigasi teknis tepat dan dapat diuji."},
            ],
            "mitre_techniques": ["T1190"],
            "is_isolated_security_lab": True,
        },
    ]
    phase4_network_labs = [
        ("LAB-NET-002", "ipv4-subnetting-vlsm", "IPv4 Subnetting dan Perencanaan VLSM", "Hitung subnet IPv4, alokasikan kebutuhan host terbesar lebih dulu, lalu verifikasi network, range, dan broadcast.", "RFC 1918 lab network", "10.10.30.0/24", "Hitung kebutuhan tiap segmen dengan kalkulator; bandingkan hasil CIDR dan VLSM.", "Setiap subnet tidak overlap dan seluruh kebutuhan host muat di blok induk."),
        ("LAB-NET-003", "vlan-trunk-stp-basics", "VLAN, 802.1Q Trunk, dan STP", "Bangun VLAN endpoint dan trunk antarswitch pada Packet Tracer, lalu amati peran STP tanpa membuat loop fisik.", "Cisco Packet Tracer 8.2.2", "VLAN 10,20,99 (simulasi)", "Buat VLAN, set access/trunk, lalu verifikasi show vlan brief dan show interfaces trunk.", "VLAN yang dibutuhkan terdaftar dan trunk membawa VLAN yang diizinkan."),
        ("LAB-NET-004", "static-routing-ospf-single-area", "Static Route dan OSPF Single Area", "Latih routing dua router memakai simulator lokal; validasi route dan reachability hanya antar prefix lab.", "Cisco Packet Tracer 8.2.2", "10.10.40.0/24 + 10.10.41.0/24", "Konfigurasikan static route lalu bandingkan dengan OSPF area 0.", "Route remote muncul dan ping antar endpoint lab berhasil."),
        ("LAB-NET-005", "dhcp-dns-nat-services", "DHCP, DNS, dan NAT pada Lab Privat", "Konfigurasikan layanan DHCP/DNS dan NAT dasar pada CHR/Ubuntu di segmen host-only.", "MikroTik CHR RouterOS v7 + Ubuntu Server LTS", "10.10.50.0/24", "Periksa lease DHCP, resolusi nama lokal, dan aturan NAT pada lab privat.", "Client menerima lease, record lokal ter-resolve, dan kebijakan NAT sesuai scope."),
        ("LAB-NET-006", "linux-ssh-firewall-logs", "Linux SSH, Firewall, dan Log", "Hardening akses SSH dan validasi firewall pada Ubuntu VM yang hanya terhubung ke host-only network.", "Ubuntu Server LTS", "10.10.60.0/24", "Validasi sshd dengan sshd -t, batasi akses lab, dan baca journalctl.", "Konfigurasi valid, layanan tetap dapat diakses dari host lab yang diizinkan."),
        ("LAB-NET-007", "wireshark-dns-tcp-dhcp", "Wireshark: DNS, TCP, DHCP, dan ICMP", "Capture trafik belajar sintetis/lokal dan identifikasi urutan protokol serta field penting.", "Wireshark", "Capture hanya pada adapter VM host-only", "Mulai capture sebelum query DNS/ping antar VM; gunakan display filter dns, tcp, dhcp, icmp.", "Evidence menjelaskan protokol, arah paket, dan field yang diamati."),
        ("LAB-NET-008", "nmap-authorized-lab-subnet", "Nmap pada Subnet Lab yang Diotorisasi", "Pelajari host discovery dan service inventory hanya pada host milik sendiri di subnet host-only.", "Nmap (opsional) + dua VM milik learner", "Target tetap di 10.10.80.0/24 host-only", "Pastikan scope ditulis dan alamat target merupakan VM sendiri sebelum menjalankan discovery terbatas.", "Daftar host/layanan cocok dengan lab; tidak ada target publik atau pihak ketiga."),
    ]
    phase4_ip_tables = {
        "LAB-NET-002": [
            {"device": "Router lab", "role": "Parent network", "iface": "LAN", "ip": "10.10.30.1/24", "notes": "Blok induk privat"},
            {"device": "Users segment", "role": "50-host subnet", "iface": "VLAN 10", "ip": "10.10.30.0/26", "notes": "Dihitung dengan VLSM"},
            {"device": "Server segment", "role": "20-host subnet", "iface": "VLAN 20", "ip": "10.10.30.64/27", "notes": "Dihitung dengan VLSM"},
        ],
        "LAB-NET-003": [
            {"device": "Switch 1", "role": "Access + root candidate", "iface": "Gi0/1 trunk", "ip": "10.10.31.2/24", "notes": "VLAN 10,20,99"},
            {"device": "Switch 2", "role": "Access switch", "iface": "Gi0/1 trunk", "ip": "10.10.31.3/24", "notes": "VLAN 10,20,99"},
            {"device": "Client PCs", "role": "VLAN endpoints", "iface": "Access ports", "ip": "VLAN 10 / VLAN 20", "notes": "Packet Tracer only"},
        ],
        "LAB-NET-004": [
            {"device": "Router 1", "role": "LAN A gateway", "iface": "G0/0 + G0/1", "ip": "10.10.40.1/24, 192.0.2.1/30", "notes": "Static then OSPF"},
            {"device": "Router 2", "role": "LAN B gateway", "iface": "G0/0 + G0/1", "ip": "192.0.2.2/30, 10.10.41.1/24", "notes": "Area 0"},
            {"device": "LAN endpoints", "role": "Reachability checks", "iface": "Access", "ip": "10.10.40.10 / 10.10.41.10", "notes": "Private simulator"},
        ],
        "LAB-NET-005": [
            {"device": "MikroTik CHR", "role": "Gateway / DHCP / NAT", "iface": "ether2", "ip": "10.10.50.1/24", "notes": "VMnet host-only"},
            {"device": "Ubuntu Server", "role": "DNS service", "iface": "ens33", "ip": "10.10.50.10/24", "notes": "Local records only"},
            {"device": "Test client", "role": "DHCP client", "iface": "ens33", "ip": "DHCP 10.10.50.100-150", "notes": "Owned VM"},
        ],
        "LAB-NET-006": [
            {"device": "Ubuntu Server", "role": "SSH / firewall target", "iface": "ens33", "ip": "10.10.60.10/24", "notes": "Host-only VM"},
            {"device": "Admin VM", "role": "Authorized SSH client", "iface": "ens33", "ip": "10.10.60.20/24", "notes": "Learner-owned VM"},
        ],
        "LAB-NET-007": [
            {"device": "Ubuntu Server", "role": "DNS/DHCP traffic source", "iface": "ens33", "ip": "10.10.70.10/24", "notes": "Host-only VM"},
            {"device": "Capture host", "role": "Wireshark observer", "iface": "VMnet host-only", "ip": "10.10.70.100/24", "notes": "Capture lab traffic only"},
        ],
        "LAB-NET-008": [
            {"device": "Scanner VM", "role": "Authorized source", "iface": "ens33", "ip": "10.10.80.10/24", "notes": "Learner-owned"},
            {"device": "Target VM", "role": "Authorized test target", "iface": "ens33", "ip": "10.10.80.20/24", "notes": "Learner-owned host-only"},
        ],
    }
    for code, slug, title, summary, software, subnet, first_detail, expected in phase4_network_labs:
        lab_defs.append({
            "lab_code": code,
            "slug": slug,
            "title": title,
            "domain": "Network Engineering" if code != "LAB-NET-006" else "Linux & Infrastructure",
            "level": "Beginner" if code in {"LAB-NET-002", "LAB-NET-003", "LAB-NET-006", "LAB-NET-007"} else "Intermediate",
            "estimated_minutes": 35,
            "summary": summary,
            "prerequisites": ["Dasar IPv4, subnetting, dan penggunaan simulator/VM lokal"],
            "software_requirements": [software],
            "diagram_kind": "isolated-lab",
            "ip_table": phase4_ip_tables[code],
            "trust_boundary": f"Cakupan terbatas pada {subnet}; jangan menghubungkan target pihak ketiga atau jaringan publik.",
            "safety_note": "Gunakan simulator atau perangkat milik sendiri. Untuk capture/pemindaian, pilih adapter host-only dan target yang tercantum pada lab.",
            "steps": [
                {"title": "Tetapkan scope dan baseline", "detail": f"Catat perangkat, versi software, dan batas jaringan: {subnet}.", "command": "", "expected": "Semua target tercatat dan berada dalam scope privat."},
                {"title": "Kerjakan dan verifikasi", "detail": first_detail, "command": "", "expected": expected},
            ],
            "troubleshooting": ["Periksa interface dan alamat IP pada setiap node.", "Pastikan versi simulator sesuai prasyarat dan adapter tetap pada segmen privat."],
            "reset_steps": ["Simpan evidence yang diperlukan, lalu revert snapshot VM atau reset project simulator."],
            "checklist": ["Scope lab dicatat", "Konfigurasi/observasi diverifikasi", "Evidence dan kesimpulan ditulis"],
            "rubric": [
                {"criterion": "Akurasi teknis", "weightPercent": 50, "description": "Langkah dan hasil sesuai konsep lab."},
                {"criterion": "Verifikasi dan evidence", "weightPercent": 30, "description": "Bukti relevan dan dapat diulang."},
                {"criterion": "Scope dan keselamatan", "weightPercent": 20, "description": "Batas jaringan dipatuhi."},
            ],
            "mitre_techniques": [],
            "is_isolated_security_lab": False,
        })
    lab_defs.extend(build_security_lab(definition) for definition in SECURITY_LAB_DEFINITIONS)

    def lab_references(ld: dict) -> list[dict[str, str]]:
        if ld.get("references"):
            return ld["references"]
        if ld["domain"] == "Cybersecurity" or ld.get("is_isolated_security_lab"):
            return [
                {"label": "NIST SP 800-61 Rev. 3", "url": "https://csrc.nist.gov/pubs/sp/800/61/r3/final", "verified": "2026-12-23"},
                {"label": "MITRE ATT&CK", "url": "https://attack.mitre.org/", "verified": "2026-12-23"},
            ]
        if ld["domain"] == "Linux & Infrastructure":
            return [{"label": "Ubuntu Server Documentation", "url": "https://documentation.ubuntu.com/server/", "verified": "2026-12-23"}]
        return [{"label": "Cisco CCNA Exam Topics", "url": "https://learningnetwork.cisco.com/s/ccna-exam-topics", "verified": "2026-12-23"}]

    for ld in lab_defs:
        lab = db.query(Lab).filter(Lab.lab_code == ld["lab_code"]).first()
        if lab is None:
            lab = Lab(
                    lab_code=ld["lab_code"],
                    slug=ld["slug"],
                    title=ld["title"],
                    domain=ld["domain"],
                    level=ld["level"],
                    estimated_minutes=ld["estimated_minutes"],
                    summary=ld["summary"],
                    prerequisites_json=json.dumps(ld["prerequisites"], ensure_ascii=False),
                    objectives_json=json.dumps(ld.get("objectives", [ld["summary"]]), ensure_ascii=False),
                    software_requirements_json=json.dumps(ld["software_requirements"], ensure_ascii=False),
                    starting_configuration_json=json.dumps(ld.get("starting_configuration", ld["software_requirements"]), ensure_ascii=False),
                    diagram_kind=ld["diagram_kind"],
                    ip_table_json=json.dumps(ld["ip_table"], ensure_ascii=False),
                    trust_boundary=ld["trust_boundary"],
                    safety_note=ld["safety_note"],
                    steps_json=json.dumps(ld["steps"], ensure_ascii=False),
                    troubleshooting_json=json.dumps(ld["troubleshooting"], ensure_ascii=False),
                    reset_steps_json=json.dumps(ld["reset_steps"], ensure_ascii=False),
                    checklist_json=json.dumps(ld["checklist"], ensure_ascii=False),
                    evidence_requirements_json=json.dumps(ld.get("evidence_requirements", ["Simpan output yang relevan dan hilangkan rahasia/PII."]), ensure_ascii=False),
                    verification_json=json.dumps(ld.get("verification", [step.get("expected", "") for step in ld["steps"]]), ensure_ascii=False),
                    rubric_json=json.dumps(ld["rubric"], ensure_ascii=False),
                    references_json=json.dumps(lab_references(ld), ensure_ascii=False),
                    mitre_techniques_json=json.dumps(ld["mitre_techniques"], ensure_ascii=False),
                    is_isolated_security_lab=ld["is_isolated_security_lab"],
                    screenshot_status="Screenshot belum tersedia — unggah bukti nyata saat menjalankan lab.",
                    status="verified",
                )
            db.add(lab)
        else:
            # Additive content refresh fills newly introduced metadata only; preserve edited content.
            defaults = {
                "objectives_json": ld.get("objectives", [ld["summary"]]),
                "starting_configuration_json": ld.get("starting_configuration", ld["software_requirements"]),
                "evidence_requirements_json": ld.get("evidence_requirements", ["Simpan output yang relevan dan hilangkan rahasia/PII."]),
                "verification_json": ld.get("verification", [step.get("expected", "") for step in ld["steps"]]),
                "references_json": lab_references(ld),
            }
            for field, value in defaults.items():
                if getattr(lab, field) in (None, "", "[]"):
                    setattr(lab, field, json.dumps(value, ensure_ascii=False))
    db.commit()

    # Career simulation tickets
    tickets = [
        {
            "ticket_code": "NOC-1042",
            "role_track": "NOC",
            "title": "Branch VLAN 20 Users Cannot Reach Internal DNS",
            "priority": "P1 Critical",
            "sla_minutes": 30,
            "summary": "Pengguna VLAN 20 gagal mengakses aplikasi internal memakai hostname; akses lewat IP masih berhasil.",
            "context": "VLAN 10 tidak terdampak. Periksa konektivitas dan firewall inter-VLAN menuju DNS 10.10.10.53.",
            "sample_log": "12:04:11 dns-client: SERVFAIL internal.nexus.lab (10.10.10.53 unreachable from 10.10.20.0/24)",
            "tasks": ["Cek reachability IP ke 10.10.10.53", "Periksa aturan firewall UDP/TCP port 53", "Susun ringkasan root cause & pencegahan"],
            "rubric": ["Identifikasi scope VLAN 20", "Pisahkan masalah DNS vs routing L3", "Laporan jelas sesuai SLA"],
            "keywords": ["dns", "53", "vlan 20", "firewall", "root cause"],
        },
        {
            "ticket_code": "NET-1105",
            "role_track": "Network Engineer",
            "title": "Inter-Switch Trunk Missing VLAN 20 After Change Window",
            "priority": "P2 High",
            "sla_minutes": 60,
            "summary": "Setelah penambahan link baru, host VLAN 20 di Switch B terputus dari gateway VLAN 20 di Switch A.",
            "context": "Host VLAN 10 tetap normal. Perubahan terakhir menyentuh allowed VLAN list.",
            "sample_log": "Gig0/1  on  802.1q  trunking  Native:99  Allowed:10,99",
            "tasks": ["Audit daftar allowed VLAN di kedua sisi trunk", "Rencanakan perubahan aman & rollback plan", "Verifikasi ping setelah perubahan"],
            "rubric": ["Menemukan missing VLAN 20 pada trunk", "Menyertakan verifikasi & rollback", "Dokumentasi change window rapi"],
            "keywords": ["trunk", "802.1q", "allowed", "vlan 20", "rollback"],
        },
        {
            "ticket_code": "INFRA-3015",
            "role_track": "IT Infrastructure",
            "title": "Disk Usage Warning at 88% on /var/log",
            "priority": "P3 Medium",
            "sla_minutes": 240,
            "summary": "Partisi /var/log pada Ubuntu Server hampir penuh tanpa mengorbankan audit trail.",
            "context": "Dilarang menghapus log audit aktif sembarangan.",
            "sample_log": "/dev/mapper/vg0-varlog  20G  17.6G  2.4G  88% /var/log",
            "tasks": ["Identifikasi file log terbesar dengan du/journalctl", "Audit logrotate & retensi journald", "Susun cleanup aman tanpa hilangkan bukti"],
            "rubric": ["Menjaga audit trail aktif", "Solusi permanen logrotate/retention", "Dokumentasi kapasitas"],
            "keywords": ["logrotate", "journald", "retention", "audit", "disk"],
        },
        {
            "ticket_code": "SOC-2088",
            "role_track": "SOC",
            "title": "Repeated Failed SSH Logins on Ubuntu Lab Host",
            "priority": "P2 High",
            "sla_minutes": 60,
            "summary": "Alert mendeteksi 48 gagal login SSH dalam 2 menit dari IP dokumentasi aman 203.0.113.45.",
            "context": "Pastikan apakah terdapat login Accepted dari IP tersebut dan petakan TTP MITRE ATT&CK.",
            "sample_log": "Dec 22 09:12:01 ubuntu-lab sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 52411 ssh2",
            "tasks": ["Klasifikasikan alert (TP/FP)", "Cek indikator Accepted login", "Rekomendasikan containment & hardening SSH"],
            "rubric": ["Mapping MITRE T1110 tepat", "Bukti log & timeline lengkap", "Rekomendasi key-only/firewall terukur"],
            "keywords": ["t1110", "brute force", "true positive", "containment", "ssh"],
        },
        {
            "ticket_code": "SOC-2110",
            "role_track": "SOC Analyst",
            "title": "After-Hours Privileged Sudo Escalation & Log Burst Triage",
            "priority": "P1 Critical",
            "sla_minutes": 45,
            "summary": "Korelasi auth.log menunjukkan burst login SSH diikuti eksekusi sudo di luar jam kerja pada host lab 10.10.20.10.",
            "context": "Gunakan workflow SOC triage / Incident Response bila relevan dan lampirkan referensi triage atau evidence Anda.",
            "sample_log": "Dec 25 02:14:09 ubuntu-lab sshd[5210]: Accepted publickey for ops-temp from 198.51.100.77 port 44120\nDec 25 02:14:44 ubuntu-lab sudo: ops-temp : TTY=pts/0 ; PWD=/home/ops-temp ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow",
            "tasks": ["Verifikasi apakah aktivitas termasuk change window resmi", "Identifikasi akun, IP sumber (198.51.100.77), dan perintah sensitif", "Susun rencana containment, rotasi kredensial, dan pelaporan insiden"],
            "rubric": ["Korelasi timeline SSH + sudo akurat", "Klasifikasi eskalasi & MITRE T1078/T1548 jelas", "Langkah containment & bukti terlampir"],
            "keywords": ["198.51.100.77", "sudo", "containment", "t1078", "change window"],
        },
        {
            "ticket_code": "SYS-3042",
            "role_track": "System Administrator",
            "title": "Systemd Web Service Crash Loop & SSH Hardening Audit",
            "priority": "P2 High",
            "sla_minutes": 90,
            "summary": "Layanan internal nginx-lab mengalami restart berulang dan audit menemukan PasswordAuthentication masih aktif.",
            "context": "Diagnosis penyebab kegagalan unit systemd lewat journalctl dan terapkan hardening SSH yang aman tanpa memutus sesi aktif.",
            "sample_log": "systemd[1]: nginx-lab.service: Main process exited, code=exited, status=1/FAILURE\nnginx: [emerg] bind() to 10.10.20.10:8080 failed (98: Address already in use)",
            "tasks": ["Identifikasi port conflict melalui ss -tlnp dan journalctl", "Validasi konfigurasi sebelum reload service (nginx -t / sshd -t)", "Dokumentasikan hardening SSH key-only dan rencana rollback"],
            "rubric": ["Diagnosis port conflict tepat", "Validasi sintaks sebelum reload", "Hardening SSH & rollback plan lengkap"],
            "keywords": ["journalctl", "ss -tlnp", "sshd -t", "port", "rollback"],
        },
    ]
    for td in tickets:
        if not db.query(CareerTicket).filter(CareerTicket.ticket_code == td["ticket_code"]).first():
            db.add(
                CareerTicket(
                    ticket_code=td["ticket_code"],
                    role_track=td["role_track"],
                    title=td["title"],
                    priority=td["priority"],
                    sla_minutes=td["sla_minutes"],
                    summary=td["summary"],
                    context=td["context"],
                    sample_log=td["sample_log"],
                    tasks_json=json.dumps(td["tasks"], ensure_ascii=False),
                    rubric_json=json.dumps(td["rubric"], ensure_ascii=False),
                    keywords_json=json.dumps(td["keywords"], ensure_ascii=False),
                    status="published",
                )
            )
    db.commit()

    # Skills
    skills = [
        ("ipv4-subnetting", "Network Engineering", "IPv4 Subnetting & CIDR/VLSM", "Network Engineer / NOC", "Perhitungan subnet, host range, dan summarization.", "NET-1"),
        ("vlan-switching", "Network Engineering", "VLAN & 802.1Q Trunking", "Network Engineer / NOC", "Segmentasi L2, trunking, dan troubleshooting switch.", "NET-2"),
        ("linux-ops", "Linux & Infrastructure", "Linux systemd, Logs & SSH", "IT Infrastructure", "Pengelolaan daemon, journald, dan hardening SSH.", "LNX-"),
        ("soc-triage", "Cybersecurity", "SOC Alert Triage & IR", "SOC / Blue Team", "Analisis log, MITRE ATT&CK, dan containment.", "SEC-"),
        ("blue-team-analysis", "Blue Team", "Security Monitoring & Detection", "SOC Analyst", "Auth-log triage, event correlation, incident investigation, and detection quality.", "SEC-BLUE"),
        ("network-security", "Network Security", "Network Security Assessment", "Network Security Engineer", "Firewall policy, segmentation, service exposure, and traffic analysis.", "SEC-NET"),
        ("web-app-security", "Web Application Security", "Web Application Security Testing", "Application Security Analyst", "Authorized authentication, authorization, input, session, and configuration review.", "SEC-WEB"),
        ("vulnerability-management", "Vulnerability Management", "Vulnerability Lifecycle Management", "Vulnerability Analyst", "Asset validation, severity, prioritization, remediation, and retest.", "SEC-VULN"),
    ]
    for slug, dom, name, role, desc, prefix in skills:
        if not db.query(Skill).filter(Skill.slug == slug).first():
            db.add(Skill(slug=slug, domain=dom, name=name, target_role=role, description=desc, related_objective_prefix=prefix))
    db.commit()

    # Original diagram media metadata records
    media_items = [
        ("IMG-DIAG-001", "Diagram Encapsulation TCP/IP", "Diagram SVG orisinal alur encapsulation.", "Original SVG", "Conceptual TCP/IP encapsulation diagram", "assets/diagrams/osi-encapsulation", "lesson", "osi-tcpip-encapsulation"),
        ("IMG-DIAG-002", "Diagram VLAN Trunking 802.1Q", "Diagram SVG orisinal link trunk.", "Original SVG", "Conceptual 802.1Q trunk diagram between two switches", "assets/diagrams/vlan-trunk", "lesson", "vlan-trunking-8021q"),
        ("IMG-DIAG-003", "Diagram Isolated Learning Lab", "Diagram SVG orisinal topologi privat CHR+Ubuntu.", "Original SVG", "Conceptual isolated home lab topology", "assets/diagrams/isolated-lab", "lab", "isolated-chr-ubuntu-baseline"),
    ]
    for aid, title, desc, lic, alt, lpath, rtype, rid in media_items:
        if not db.query(MediaAsset).filter(MediaAsset.asset_id == aid).first():
            db.add(
                MediaAsset(
                    asset_id=aid,
                    title=title,
                    description=desc,
                    publisher="NEXUS",
                    license=lic,
                    attribution="Original NEXUS Conceptual Diagram",
                    date_accessed="2026-12-22",
                    alt_text=alt,
                    local_path=lpath,
                    related_content_type=rtype,
                    related_content_id=rid,
                    verification_status="Verified",
                )
            )
    db.commit()

    indexed = rebuild_fts_index(db)
    return {
        "paths": db.query(LearningPath).count(),
        "courses": db.query(Course).count(),
        "lessons": db.query(Lesson).count(),
        "questions": db.query(Question).count(),
        "labs": db.query(Lab).count(),
        "tickets": db.query(CareerTicket).count(),
        "sources": db.query(SourceReference).count(),
        "fts_indexed": indexed,
    }


if __name__ == "__main__":
    from app.core.config import get_settings
    from app.db.session import Base, get_sessionmaker, init_db_runtime

    cfg = get_settings()
    engine = init_db_runtime(cfg.db_path)
    Base.metadata.create_all(bind=engine)
    with get_sessionmaker()() as session:
        summary = seed_all(session)
        print("NEXUS seed complete:", summary)
