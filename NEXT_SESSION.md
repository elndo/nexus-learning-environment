# NEXT SESSION — NEXUS

**Checkpoint:** Phase 4 Virtual Lab Center completed; Phase 5 is next. Current implementation checkpoint: `bd0e57d` (Phase 4 work before the follow-up additions in this session).

## What is already implemented

- Phase 4 API for lab catalog/detail, user lab attempt, checklist/rubric scoring, safety acknowledgment, evidence upload/download, IPv4 subnet calculation, and largest-first VLSM allocation.
- 10 seeded labs: isolated CHR/Ubuntu baseline, SOC auth-log sample, isolated web security prep, IPv4/VLSM, VLAN/STP, static/OSPF, DHCP/DNS/NAT, Linux SSH/firewall, Wireshark, and Nmap on an authorized private subnet.
- React Flow interactive schematic generated from each lab IP table. It is conceptual and is not a simulator project or a verified running topology.
- Per-lab downloadable templates/datasets, evidence validation and ownership checks, persisted completion checklist and rubric.
- Python 3.12.4 and `apps/backend/.venv` were recovered using the existing Python installation. Do not reinstall Python globally.

## Verified in this session

- Backend: `python -m pytest -v -p no:cacheprovider --basetemp=.pytest-tmp` — 11/11 passed.
- Backend migration: Alembic upgrade to head succeeded against a throwaway DB under `.pytest-tmp`.
- Backend syntax: `python -m compileall -q app` passed. There is no backend lint/typecheck script configured.
- Frontend typecheck and lint passed.
- Frontend Vitest: 4/4 passed. Vitest config disables CSS injection for jsdom; a `ResizeObserver` shim supports React Flow.
- Production build passed with React Flow in a lazy-loaded Labs page chunk: app JS 283.15 kB, Labs chunk 276.62 kB (94.20 kB gzip).
- Upload tests cover extension/magic validation, CSRF/safety gate, request/file size limit, ownership isolation, safe download headers, and traversal rejection.

## Next work — Phase 5

1. Read current `CybersecurityPage.tsx`, relevant seed content, `sample-auth.log`, project spec sections 3.3, 4.3, 9, and Phase 5 backlog.
2. Build the first vertical slice: local synthetic auth-log triage workspace with search/filter, event summaries, and explicit authorized/defensive scope. Avoid active scanning or external targets.
3. Add API/data validation only if persistence or filtering requires it; keep dataset local and synthetic. Add unit/integration tests for parsing, counts, and safe rendering.
4. Then continue SOC alert triage, incident response, MITRE ATT&CK mappings, and controlled isolated web security labs.
5. Update all project tracking docs and create a Git checkpoint after tests.

## Known issues / boundaries

- `TestClient` emits one Starlette deprecation warning involving `httpx`; all tests pass.
- npm audit reported 10 vulnerabilities (4 moderate, 3 high, 3 critical); do not run `npm audit fix --force` without dependency impact review. Revisit in Phase 7.
- No Playwright/manual browser visual pass has been run. Frontend integration is covered by component tests/build; API integration by Pytest.
- Backend lint/type-check tooling is not configured. Python syntax compilation and tests ran successfully.
- Keep execution sequential on the 8 GB RAM target; bind development servers to loopback.
