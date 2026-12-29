# NEXUS Security Audit — Phase 5

**Reviewed:** 2026-12-23. Runtime is local-first and default dev server binds loopback. No external security scan is performed by NEXUS labs.

## npm dependency audit

Initial `npm audit --json` reported 10 findings: 4 moderate, 3 high, 3 critical. The vulnerable paths were:

| Package / severity | Context and dependency path | Fix review |
| --- | --- | --- |
| `@vitest/mocker` moderate | Nested under `vitest`; path traversal/arbitrary file read and mock registration advisories in the test tool. | Fixed by Vitest 5.1.2 (major). No production bundle exposure. |
| `esbuild` moderate | `vite-node` / Vitest nested dev build dependencies. | Fixed by Vitest 5.1.2; Vite 6.4 peer range is supported. |
| `jsdom` high | Direct test-only DOM environment; `parse5` transitive parser. | Updated to jsdom 31.3.0 (major). Runtime app does not consume jsdom. |
| `parse5` high | Transitive under jsdom test environment. | Fixed by jsdom 31.3.0. |
| `react-router` high; `react-router-dom` moderate | Runtime route handling; direct `react-router-dom` dependency. | Updated to React Router DOM 7.18.8 (major); React >=18 supported. Removed obsolete v7 future props. Full tests/typecheck/build passed. |
| `tinypool` critical | Vitest worker pool, test-only. | Fixed by Vitest 5.1.2. |
| nested `vite` critical | `vite-node` and Vitest test-server dependency, not production serving. | Fixed by Vitest 5.1.2; project direct Vite remains 6.4.6. |
| `vite-node` moderate | Vitest test runner dependency. | Fixed by Vitest 5.1.2. |
| `vitest` critical | Direct test dependency; advisory concerns its UI server serving/reading/executing arbitrary files. NEXUS uses `vitest run`, not Vitest UI server. | Updated to Vitest 5.1.2; Node 24.18 and Vite 6.4.6 satisfy published engines/peers. |

Post-upgrade `npm audit --json`: **0 vulnerabilities** (378 resolved dependency nodes). No `--force` was used. The npm package manager reports one pending install-script review for `esbuild@0.25.12`; it is the expected bundler binary installer, and production build passed. No other install scripts were approved or run manually.

## Backend test-client warning

FastAPI/Starlette's installed TestClient explicitly prefers `httpx2` and falls back to deprecated `httpx`. Added `httpx2>=2.18.1,<3` while retaining `httpx` compatibility; Pytest full suite passes with the warning removed.

## Remaining security limits

- No optional antivirus/CDR scanning on uploaded lab evidence. Uploads are size-bounded, type/magic checked where applicable, stored under generated names, checksummed and owner-scoped; use local trusted evidence only.
- Rubric scores and scope acknowledgment are learner/analyst attestations. NEXUS cannot independently prove a physical or production operation occurred.
- Web labs are static synthetic review cards, not a deliberately vulnerable web server. This avoids running vulnerable services; interactive live exploit practice is not provided.
- Manual browser/Playwright mobile review was not run in this environment.
- No backend mypy/Ruff gate is configured yet. Pytest and `compileall` are the current backend checks.

## Phase 7C dependency recheck

- `npm audit --json` was attempted during the Phase 7C QA pass, but the runner could not resolve `registry.npmjs.org` (`EAI_AGAIN`). No current dependency-audit result was produced.
- The earlier zero-vulnerability result above remains the last successful audit; rerun `npm audit --json` when registry access is available before recording final release readiness.
