# NEXT SESSION — NEXUS

**Current checkpoint:** OWASP/WSTG curriculum code and docs are implemented and tested; Git checkpoint pending. Safe Log Import checkpoint: `0c1e94f`. Incident Response: `808c5ee`; SOC: `f8113f6`.

## Completed Phase 5 milestones
1. Safe Log Import: formats and limits documented at `docs/security/LOG_IMPORT_FORMAT_SUPPORT.md`; backend 32/32, frontend 9/9, empty DB migration verified at `39d6d866c350`.
2. OWASP/WSTG: 10 OWASP Top 10:2025 lessons plus WSTG v4.2 checklist; official version/date registries in `docs/security/`; searchable catalog/learning path and user progress. Full backend 34/34; frontend 9/9; lint/typecheck/build pass.

## Next milestone: Security Labs and Integration QA
- Audit current Lab seed/model/API, question bank/exam engine, evidence and Skill/Assessment APIs.
- Ensure each existing relevant lab (Blue Team, network security, web application security, vulnerability management) contains all mandatory fields: ID/title, objectives, prerequisites, difficulty/duration, authorized scope, environment/topology/config, instructions, expected output, hints/troubleshooting, evidence requirements, verification, cleanup, assessment rubric, references.
- Add missing lab lesson content and tests. Retain local-only targets and do not add arbitrary shell execution/scanning.
- Connect lab attempts/evidence and valid rubric assessments to persistent user progress and Skill Matrix without granting skill from opening/completion checkboxes alone. Build a scored, auditable assessment path if existing APIs do not cover it.
- Verify dashboard/catalog, API isolation, SOC import-to-triage, incident evidence/report, OWASP lessons, lab completion and assessment. Then perform dependency/security review and update docs/checkpoint.

## Known limits/issues
- npm audit last reported 10 findings: 4 moderate, 3 high, 3 critical. Analyze majors and dependency paths before fixes; no blind `--force`.
- Starlette TestClient emits a deprecation warning recommending `httpx2`; compatibility unassessed.
- Default development SQLite DB is behind Alembic head; it was not modified. Empty disposable DB validated migration chain.
- UI manual/Playwright responsive review and backend lint/typecheck tooling are still outstanding.
