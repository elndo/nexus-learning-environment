# NEXT SESSION — NEXUS

**Checkpoint:** Phase 4 completed (`7e61d53`). Base Phase 5 UI checkpoint `299b5c6`; SOC persistence milestone implemented and awaiting checkpoint commit.

## Existing implementation

- Phase 4 API supports lab catalog/detail, user attempt, checklist/rubric scoring, safety acknowledgment, evidence upload/download, IPv4 CIDR calculation, and VLSM allocation.
- Ten seeded labs cover CHR/Ubuntu baseline, SOC auth-log sample, isolated web security prep, subnetting/VLSM, VLAN/STP, static/OSPF, DHCP/DNS/NAT, Linux SSH/firewall, Wireshark, and Nmap on an authorized private subnet.
- React Flow schematic is generated from lab IP tables. It is conceptual and does not claim a tested Packet Tracer/VMware project.
- Python 3.12.4 and `apps/backend/.venv` were recovered using the existing Python installation. Do not reinstall Python globally.
- Phase 5 now has a local dataset/alert API (`/api/security`), timestamped auth.log timeline, threshold-based SSH failure alert reasoning, a possible MITRE T1110 mapping with source metadata, and user-scoped triage save/open history.
- Migration `c71a9d32e841` adds triage snapshots with alert/evidence, analyst and MITRE assessments, notes, scope acknowledgment, and audit logging. Data is loaded from a fixed safe child path.
- UI uses API data when backend is online and retains a clearly labeled local preview while offline. Saving requires login and scope acknowledgment.

## Verification results

- Backend Pytest: 14/14 passed, including evidence-window correctness and cross-user triage integration tests.
- Alembic upgrade from an empty DB through `c71a9d32e841` passed against a throwaway SQLite DB.
- Backend `compileall` passed. No backend lint/typecheck command is configured.
- Frontend typecheck and lint passed after Phase 5 UI changes.
- Vitest: 7/7 passed (5 UI tests + 2 auth-log parser tests).
- Production build passed after API-connected SOC workspace changes.
- Phase 4 upload tests cover extension/magic bytes, safety/CSRF gate, request/file limits, cross-user denial, attachment/nosniff, and traversal rejection.

## Next work (Phase 5 remains active)

1. Build persisted user-scoped incident workflow for all seven lifecycle stages, with checklist, notes, timeline, evidence, report export, rubric, and transition tests.
2. Add safe local log import with size/encoding validation, then extend alert grouping and filters without accepting arbitrary filesystem paths.
3. Add sourced OWASP/WSTG, defensive monitoring, and ATT&CK curriculum; give every security lab explicit scope, evidence, verification, cleanup, and assessment.
4. Add UI integration coverage for authenticated save/reopen. Current backend tests prove persistence/isolation; UI tests cover offline guard.
5. Keep Phase 5 in progress until all acceptance criteria pass; then continue Phase 6 and Phase 7/final release.

## Open issues

- `TestClient` reports one Starlette deprecation warning involving `httpx`; tests pass.
- npm audit reported 10 vulnerabilities (4 moderate, 3 high, 3 critical); review in Phase 7. Do not use `npm audit fix --force` without impact review.
- No Playwright/manual responsive browser pass has run. Backend lint/typecheck tools are not configured.
- Keep work sequential for the Windows 11 / 8 GB RAM target; servers must bind to loopback by default.
- Current checks: backend Pytest 14/14; frontend lint/typecheck/build and Vitest 7/7 pass. One Starlette/httpx deprecation warning remains.
- Migration was tested only on a throwaway DB; no user database was modified. Temporary generated test files under `apps/backend/.pytest-tmp` should be cleaned before committing.
