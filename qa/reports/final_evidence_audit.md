# HUMEEN OS — Final Evidence Audit

- **Repository Root**: `C:/deepak/coding/HUMEEN AI Company` (`c:\deepak\coding\HUSEEM AI Company` is a Windows junction to the same directory)
- **Branch**: `demo-preview`
- **Database**: Local MySQL 8.4.9 (`127.0.0.1:3306/humeen_erp`)
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> `0` errors (`1630` modules transformed, built in `6.69s`)
- **Pytest Enterprise Suite**: `qa/enterprise_full_coverage/test_enterprise_suite.py` -> `200 passed in 9.51s`, `0 failed`, `0 skipped`, `0 xfailed` (JUnit XML: `qa/reports/enterprise_test_results.xml`)
- **Playwright Route Audit**: `qa/inspect_console_and_3routes.mjs` -> `7/7` routes loaded with `0` console errors
- **Role Matrix**: `qa/verify_role_matrix.py` -> exited with code `0`
- **Accounts**: `27/27` active users verified via `/api/v1/auth/login` and `/api/v1/auth/me`
- **Branches**: Strictly `2` active branches (`CBE`, `CH`); `All Branches` restricted to `Founder` and `Super Admin` only.
