# NEXT SESSION — NEXUS

**Checkpoint:** Safe Log Import milestone is implemented; pending Git checkpoint at session handoff. Migration `39d6d866c350` follows incident response `43eace1a1f62` and SOC triage `c71a9d32e841`.

## Completed in current milestone
- Import supports RFC3164-style Linux auth.log/syslog and NEXUS JSONL only. See `docs/security/LOG_IMPORT_FORMAT_SUPPORT.md`.
- Preview, safe internal storage, owner-scoped history/detail/export, triage integration and UI workflow are implemented.
- Backend 32/32; frontend Vitest 9/9; frontend lint/typecheck/build pass; empty DB migration and Alembic drift check pass.

## Next milestone: OWASP/WSTG curriculum
- Official source check on 2026-12-23: OWASP Top 10 2025 is the latest release. WSTG v4.2 is the latest stable release; v5.0 is still in development. Use versioned sources and preserve attribution.
- Create curriculum content integrated with searchable/readable/completable existing lesson and learning-path APIs, not disconnected static UI. Cover all 10 Top 10 2025 categories, with overview/objectives/prereqs/concepts/attack surface/risk/safe local demo/detection/mitigation/checklist/knowledge check/assessment/reference.
- Map WSTG v4.2 official categories and test IDs to Top 10 categories. State authorized local scope and test boundaries. Build backend and frontend coverage before moving to security labs.
- No destructive database operations. Prefer idempotent additive seed/content updates and test progress persistence/assessment linkage.

## After curriculum
- Inspect lab schema, seed and APIs; close every mandatory field per requested security lab, add assessment/evidence verification integration and local-only scope. Test all; then perform final Phase 5 security/dependency audit and update docs.

## Known issues
- Existing Starlette `TestClient` deprecation warning recommends `httpx2`; assess compatibility without breaking FastAPI/Starlette constraints.
- `npm audit` previously/currently reports 10 vulnerabilities (4 moderate, 3 high, 3 critical); remediation needs major-version compatibility analysis; do not use `npm audit fix --force` blindly.
- Default developer SQLite DB is behind migration head. It was intentionally not upgraded; throwaway empty DB verified the full chain.
- Browser manual/Playwright responsive review and backend lint/typecheck tools remain outstanding.
