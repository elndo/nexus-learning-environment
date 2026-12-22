# NEXUS — System Architecture Overview

```text
+-------------------------------------------------------------------+
|                   USER INTERFACES (Browser / PWA)                 |
|     Desktop (http://localhost)  •  Mobile/Tablet (LAN HTTPS*)     |
+-------------------------------------------------------------------+
                                |
                                v
+-------------------------------------------------------------------+
|                  FRONTEND — apps/frontend                         |
|   React + TypeScript + Vite + Tailwind CSS + React Router         |
|   React Flow (Topology) • Recharts (Analytics) • Safe Markdown    |
+-------------------------------------------------------------------+
                                |  REST JSON API (Cookie + CSRF)
                                v
+-------------------------------------------------------------------+
|                  BACKEND — apps/backend                           |
|   FastAPI (127.0.0.1:8000) • Pydantic v2 • SQLAlchemy 2.x         |
|   Auth & RBAC • Rate Limit • Upload Validator • Audit Logger      |
|   Domain Modules: Identity | Learning | Assessment | Labs |       |
|                   Cybersecurity | Career | Skills | Admin/Backup  |
+-------------------------------------------------------------------+
           |                              |
           v                              v
+-------------------------+   +-------------------------------------+
|   SQLite + FTS5 DB      |   |      Local Managed Asset Store      |
|   data/nexus.db         |   |   assets/ (diagrams/lab-files)      |
|   Alembic migrations    |   |   data/evidence/ (UUID, non-exec)   |
+-------------------------+   +-------------------------------------+
                                          |
                                 Manual / File-based (no shell exec)
                                          v
                              +-------------------------------------+
                              |     External Isolated Lab Tools     |
                              |  VMware • Ubuntu • MikroTik CHR     |
                              |  Packet Tracer • Wireshark • Nmap   |
                              +-------------------------------------+
```

## Batasan Keamanan (Trust Boundaries)
1. **Browser → FastAPI:** Validasi Pydantic ketat, cookie `HttpOnly` + CSRF token, CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, CORS ketat localhost.
2. **FastAPI → Filesystem:** Hanya mengakses direktori allowlist terkelola dengan `Path.resolve()` + boundary check trailing separator; nama file upload diacak dengan UUID.
3. **NEXUS → External Lab Tools:** Tidak pernah memanggil command shell dari browser. Integrasi berjalan melalui panduan terstruktur, download config/lab files, upload evidence, dan parser file pasif (PCAP metadata, Nmap XML via `defusedxml`).
