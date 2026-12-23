# NEXT SESSION — NEXUS

**Checkpoint:** SOC persistence `f8113f6`; Incident Response workflow commit `808c5ee`, migration `43eace1a1f62` (Phase 5 remains in progress).

## Existing implementation

- Phase 4 API supports lab catalog/detail, user attempt, checklist/rubric scoring, safety acknowledgment, evidence upload/download, IPv4 CIDR calculation, and VLSM allocation.
- Ten seeded labs cover CHR/Ubuntu baseline, SOC auth-log sample, isolated web security prep, subnetting/VLSM, VLAN/STP, static/OSPF, DHCP/DNS/NAT, Linux SSH/firewall, Wireshark, and Nmap on an authorized private subnet.
- React Flow schematic is generated from lab IP tables. It is conceptual and does not claim a tested Packet Tracer/VMware project.
- Python 3.12.4 and `apps/backend/.venv` were recovered using the existing Python installation. Do not reinstall Python globally.
- Phase 5 now has a local dataset/alert API (`/api/security`), timestamped auth.log timeline, threshold-based SSH failure alert reasoning, a possible MITRE T1110 mapping with source metadata, and user-scoped triage save/open history.
- Migration `c71a9d32e841` adds triage snapshots with alert/evidence, analyst and MITRE assessments, notes, scope acknowledgment, and audit logging. Data is loaded from a fixed safe child path.
- UI uses API data when backend is online and retains a clearly labeled local preview while offline. Saving requires login and scope acknowledgment.
- Incident response adds eight persistence tables: incidents, status history, stage checklist, timeline events, evidence, notes, rubric assessments, and versioned report snapshots. Child rows are queried with incident and owner IDs.
- `POST /api/incidents/from-triage` creates one incident per owned saved triage and snapshots its alert and SOC evidence. API supports severity/priority/findings, checklist claims, notes, ordered timeline events, owned SOC/lab evidence links, stage transitions/skip/exception, closure, six-score rubric, report generation/preview, and JSON export.
- Transitions distinguish performed, simulated, recommended, and not applicable. Checklist claims are recorded separately; reports state NEXUS does not independently verify operational execution.
- Incident workspace is mounted in Cybersecurity Center and loads/saves dashboard, detail, triage conversion, stage/progress, evidence, notes/findings, transitions, rubric, and reports through the API.

## Verification results

- Backend Pytest: 21/21 passed, including all seven stages, skip/exception validation, CSRF, invalid transitions, evidence isolation, timeline ordering, rubric/report, and data after application restart.
- Alembic upgrade from an empty DB through `43eace1a1f62` passed against throwaway SQLite DBs; `alembic check` found no model/migration drift.
- Backend `compileall` passed. No backend lint/typecheck command is configured.
- Frontend typecheck, lint, and production build passed; Vitest 8/8 (incident workspace test, five App tests, two auth-log parser tests).
- Phase 4 upload tests cover extension/magic bytes, safety/CSRF gate, request/file limits, cross-user denial, attachment/nosniff, and traversal rejection.

## Next work (Phase 5 remains active)

1. Extend UI interaction tests for stage transitions, checklist/error states, report export, and responsive behavior; current UI test covers API-backed create/detail and backend tests cover lifecycle/security.
2. Complete remaining Phase 5: safe local log import, sourced OWASP/WSTG and defensive curriculum, and security labs with scope, evidence, verification, cleanup, and assessment.
3. Keep Phase 5 in progress until its full acceptance criteria pass; then continue Phase 6 and Phase 7/final release.

## Open issues

- `TestClient` reports one Starlette deprecation warning involving `httpx`; tests pass.
- npm audit reported 10 vulnerabilities (4 moderate, 3 high, 3 critical); review in Phase 7. Do not use `npm audit fix --force` without impact review.
- No Playwright/manual responsive browser pass has run. Backend lint/typecheck tools are not configured.
- Keep work sequential for the Windows 11 / 8 GB RAM target; servers must bind to loopback by default.
- Current checks: backend Pytest 21/21; frontend lint/typecheck/build and Vitest 8/8 pass. One Starlette/httpx deprecation warning remains.
- Revision `43eace1a1f62` was tested only on throwaway databases; no user database was modified. No Playwright or manual desktop/mobile visual review was run.
