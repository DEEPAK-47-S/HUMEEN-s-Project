# HUMEEN OS — Final Enterprise Release Acceptance (`demo-preview`)

- **Repository Root**: `C:/deepak/coding/HUMEEN AI Company`
- **Database**: Local MySQL 8.4.9 (`humeen_erp`, `101` tables, `2` active branches `CH` and `CBE`)
- **Accounts**: `27/27` active users verified via `/api/v1/auth/login` and `/api/v1/auth/me`.
- **503-Test Enterprise Suite (`qa/enterprise_500_tests/test_enterprise_500.py`)**:
  - Collected: `503` | Passed: `489` | Failed: `14` | Skipped: `0` (JUnit XML: `qa/reports/enterprise_500_results.xml`)
- **200-Test Baseline (`qa/enterprise_full_coverage/test_enterprise_suite.py`)**:
  - Collected: `200` | Passed: `200` | Failed: `0` | Skipped: `0`
- **Playwright E2E**:
  - `qa/verify_branch_switching_e2e.mjs`: `PASS` (`CH`, `CBE`, `All Branches` across 6 routes, `0` console errors)
  - `qa/verify_rc_e2e.mjs`: `PASS` (`0` console errors)
  - `qa/inspect_console_and_3routes.mjs`: `7/7` routes loaded, `0` console errors
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> `PASS` (`1630` modules, `10.41s`).
