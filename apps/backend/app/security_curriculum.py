"""Original OWASP Top 10:2025 and WSTG v4.2 curriculum seed data."""

from __future__ import annotations

OWASP_TOP10_VERIFIED = "2026-12-23"
OWASP_SOURCE = "https://top10.owasp.org/2025/"
WSTG_SOURCE = "https://wstg.owasp.org/v4.2/"

TOP10 = [
    ("A01", "Broken Access Control", "Authorization rules fail to constrain a caller to permitted objects and actions.", "Compare anonymous, owner, and second-user access against the same local object; record expected and actual decisions.", "Deny by default, enforce object-level authorization on every request, and test role and ownership boundaries."),
    ("A02", "Security Misconfiguration", "Unsafe defaults, exposed features, or inconsistent deployment settings increase attack surface.", "Inspect a local training application's headers, debug mode, error responses, and enabled routes.", "Use reviewed configuration baselines, remove unused features, protect secrets, and verify changes in deployment."),
    ("A03", "Software Supply Chain Failures", "Compromise or weakness in dependencies, build inputs, and update processes can reach production software.", "Review a generated local dependency report and trace one direct dependency to its transitive path.", "Pin and inventory dependencies, verify provenance, monitor advisories, and rehearse a tested update process."),
    ("A04", "Cryptographic Failures", "Sensitive data can be exposed when cryptography or key handling is absent or unsuitable.", "In a local toy configuration, identify plaintext secrets and compare with a documented protected-storage design; do not handle real credentials.", "Minimize retained sensitive data, use vetted libraries and modern protocols, and separate key lifecycle from data."),
    ("A05", "Injection", "Untrusted input changes the meaning of a command, query, template, or interpreter operation.", "Use a provided local mock form and harmless marker strings to compare parameterized handling with output encoding.", "Use parameterized APIs, context-aware encoding, strict input types, and least-privilege service identities."),
    ("A06", "Insecure Design", "Missing threat-driven requirements or unsafe workflows leave structural security gaps.", "Model a local password-reset flow with assets, trust boundaries, abuse cases, and failure states.", "Define security requirements and abuse cases early, use safe defaults, and test design controls as acceptance criteria."),
    ("A07", "Authentication Failures", "Identity proof, credential lifecycle, or session controls can permit account compromise.", "Review synthetic login events and a local session lifecycle diagram; do not attack external accounts.", "Use strong password storage, rate controls, MFA where appropriate, secure session rotation, and recovery safeguards."),
    ("A08", "Software or Data Integrity Failures", "Untrusted updates, artifacts, or serialized data may be accepted without integrity checks.", "Compare a supplied local manifest digest with a deliberately mismatched training artifact.", "Verify trusted provenance and integrity, restrict deserialization, and protect build and update paths."),
    ("A09", "Security Logging and Alerting Failures", "Insufficient or unsafe telemetry delays detection and can hide incident evidence.", "Import a provided synthetic auth.log and explain which events are absent, duplicated, or actionable.", "Log security-relevant outcomes safely, protect logs, define alert owners, and validate detection coverage."),
    ("A10", "Mishandling of Exceptional Conditions", "Unexpected errors and partial failures can bypass controls or disclose internal details.", "Exercise known malformed input against a local fixture and compare safe error handling with a generic failure.", "Fail safely, preserve invariant checks across error paths, avoid sensitive details in responses, and test degraded states."),
]

WSTG_CATEGORIES = [
    ("INFO", "Information Gathering", "Inventory routes, technologies, and trust boundaries on the authorized local target.", "A02,A06"),
    ("CONF", "Configuration and Deployment Management Testing", "Review deployment, platform, files, and exposed management surfaces.", "A02,A03,A08"),
    ("IDENT", "Identity Management Testing", "Review identity lifecycle, registration, and account enumeration behavior.", "A01,A07"),
    ("ATHN", "Authentication Testing", "Check authentication paths, credentials, recovery, and MFA controls.", "A07"),
    ("ATHZ", "Authorization Testing", "Check object, function, and role boundaries using owned local test accounts.", "A01,A06"),
    ("SESS", "Session Management Testing", "Review cookie, token, rotation, expiry, and logout behavior.", "A01,A07"),
    ("INPV", "Input Validation Testing", "Test validation and safe handling of input in a local fixture.", "A05,A10"),
    ("ERRH", "Error Handling", "Inspect error paths for invariant preservation and information disclosure.", "A02,A10"),
    ("CRYP", "Cryptography", "Review transport, storage, secrets, and cryptographic configuration.", "A04"),
    ("BUSL", "Business Logic Testing", "Check workflow rules, limits, sequencing, and abuse cases.", "A01,A05,A06,A10"),
    ("CLNT", "Client-side Testing", "Review browser-side trust boundaries, DOM sinks, and client storage.", "A01,A05,A08"),
    ("APIT", "API Testing", "Review API inventory, authorization, input, and resource controls.", "A01,A05,A09,A10"),
]


def make_top10_lesson(code: str, name: str, overview: str, demo: str, mitigation: str) -> dict:
    slug = f"owasp-2025-{code.lower()}"
    return {
        "slug": slug,
        "title": f"OWASP Top 10:2025 {code} — {name}",
        "summary": overview,
        "objectives": [f"Menjelaskan risiko {name} dan dampaknya.", "Menentukan bukti yang diperlukan untuk menguji kontrol secara aman.", "Mengusulkan mitigasi dan verifikasi yang dapat diuji."],
        "prerequisites": ["Dasar HTTP dan aplikasi web", "Gunakan hanya target lokal yang disediakan NEXUS"],
        "sections": [
            {"id": "overview", "heading": "Overview dan konsep", "paragraphs": [overview, "Kategori OWASP adalah awareness taxonomy, bukan bukti bahwa aplikasi tertentu rentan. Hubungkan klaim dengan konteks, aset, dan bukti yang diamati."]},
            {"id": "surface-risk", "heading": "Attack surface dan risiko", "paragraphs": [f"Attack surface latihan: endpoint, input, identitas, konfigurasi, atau pipeline lokal yang relevan dengan {name}.", "Dampak bergantung pada akses, data, dan blast radius. Catat prasyarat eksploitasi dan tingkat keyakinan; jangan menyimpulkan kompromi dari indikator tunggal."]},
            {"id": "safe-demo", "heading": "Safe demonstration", "paragraphs": [demo, "Scope: localhost atau fixture NEXUS yang sengaja disediakan; tanpa pemindaian jaringan eksternal, brute force, atau data nyata."]},
            {"id": "detect-mitigate", "heading": "Detection dan mitigation", "paragraphs": ["Detection: dokumentasikan request/response atau konfigurasi yang dapat direproduksi, timestamp, actor test, dan hasil kontrol negatif.", mitigation]},
            {"id": "checklist", "heading": "Testing checklist dan assessment", "paragraphs": ["Tetapkan izin dan target; siapkan baseline; jalankan satu variasi terkontrol; simpan bukti minimal; verifikasi kontrol; bersihkan fixture; laporkan keterbatasan dan rekomendasi terpisah dari tindakan yang benar-benar dilakukan.", "Rubric formatif (0–2 tiap kriteria): klasifikasi risiko dengan alasan; evidence dapat direproduksi dan sesuai scope; mitigasi sepadan; retest serta cleanup dicatat. 0 = tidak ada/tidak aman, 1 = sebagian, 2 = akurat dan dapat diverifikasi. Skor lesson ini belum menaikkan Skill Matrix; gunakan assessment terintegrasi setelah milestone labs."]},
        ],
        "knowledge_check": [{"id": f"{slug}-kc1", "prompt": f"Apa bukti paling tepat saat menguji {name}?", "options": [{"id": "a", "text": "Request dan hasil kontrol yang dapat direproduksi pada target lokal berizin", "isCorrect": True, "reason": "Bukti terikat scope dan dapat diuji ulang."}, {"id": "b", "text": "Nama kategori OWASP saja", "isCorrect": False, "reason": "Taxonomy tidak membuktikan kerentanan."}]}],
        "practice_prompt": f"Tulis temuan latihan {code}: scope lokal, bukti teramati, dampak bersyarat, mitigasi, verification, dan cleanup.",
        "references": [{"label": f"OWASP Top 10:2025 {code} — {name}", "url": f"{OWASP_SOURCE}#{code.lower()}-2025---{name.lower().replace(' ', '-')}", "version": "OWASP Top 10:2025", "verified": OWASP_TOP10_VERIFIED}, {"label": "OWASP Web Security Testing Guide v4.2", "url": WSTG_SOURCE, "version": "4.2", "verified": OWASP_TOP10_VERIFIED}],
    }


def make_wstg_lesson() -> dict:
    checks = [f"{code} — {title}: {purpose} (mapping Top 10 {mapping}). Jalankan hanya pada localhost/fixture berizin; catat tujuan, bukti, hasil, dan cleanup." for code, title, purpose, mapping in WSTG_CATEGORIES]
    return {
        "slug": "owasp-wstg-v42-checklist",
        "title": "OWASP WSTG v4.2 — Authorized Test Planning Checklist",
        "summary": "Checklist belajar berdasarkan 12 kategori pengujian WSTG v4.2, dipetakan ke OWASP Top 10:2025.",
        "objectives": ["Menjelaskan tujuan dan batas pengujian tiap kategori WSTG.", "Memilih pemeriksaan sesuai scope dan bukti.", "Memetakan pengujian ke risiko OWASP tanpa menganggap mapping sebagai temuan."],
        "prerequisites": ["OWASP Top 10:2025 lessons", "Local NEXUS training fixture"],
        "sections": [{"id": "purpose", "heading": "Tujuan dan batas", "paragraphs": ["WSTG menyediakan kategori dan skenario pengujian; checklist ini merangkum tujuan dalam kata-kata NEXUS dan tidak menyalin prosedur lengkap.", "Target hanya localhost atau lab yang dicantumkan. Dilarang menguji sistem publik atau sistem tanpa izin tertulis."]}, {"id": "categories", "heading": "Kategori dan checklist", "paragraphs": checks}, {"id": "method", "heading": "Metode pencatatan dan assessment", "paragraphs": ["Untuk setiap kategori pilih Not Applicable atau catat rencana, hasil observed, evidence ID, remediation, retest, dan batas coverage. Mapping Top 10 adalah hubungan pembelajaran, bukan konfirmasi eksploitabilitas.", "Rubric formatif: scope/tujuan, evidence yang sesuai, interpretasi hasil, dan remediation/retest masing-masing dinilai 0–2. Tidak ada skor jika tindakan/bukti belum dilakukan; lesson checklist saja belum mengubah Skill Matrix."]}],
        "knowledge_check": [{"id": "wstg-v42-kc1", "prompt": "Kapan WSTG checklist dianggap sebagai bukti kerentanan?", "options": [{"id": "a", "text": "Setelah hasil teramati pada scope berizin dicatat dan dapat diverifikasi", "isCorrect": True, "reason": "Checklist sendiri hanya rencana atau cakupan."}, {"id": "b", "text": "Saat kategori dipilih", "isCorrect": False, "reason": "Pemilihan bukan hasil pengujian."}]}],
        "practice_prompt": "Pilih dua kategori relevan pada fixture localhost, tulis tujuan, scope, bukti minimal, hasil, cleanup, dan retest.",
        "references": [{"label": "OWASP Web Security Testing Guide v4.2 (stable)", "url": WSTG_SOURCE, "version": "4.2", "verified": OWASP_TOP10_VERIFIED}, {"label": "OWASP Top 10:2025", "url": OWASP_SOURCE, "version": "2025", "verified": OWASP_TOP10_VERIFIED}],
    }
