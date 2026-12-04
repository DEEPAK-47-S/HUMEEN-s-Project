# HUMEEN OS — Executive Analytics Acceptance (`demo-preview`)

- **Application Commit Tested**: `25add02` | **Test/Report Commit**: `aebf850` (updated upon this commit)
- **Role-Specific Branch Isolation (`X-Branch-Id` Header Tampering)**:
  - `qa.founder@example.com`: `ALL` -> `ALL_BRANCHES`, `CH` -> `CH` -> **PASS**
  - `qa.admin@example.com`: `ALL` -> `ALL_BRANCHES`, `CH` -> `CH` -> **PASS**
  - `qa.branchmanager@example.com` (`CBE`): `X-Branch-Id: ALL` or `CH` -> locked to `CBE` (`0a9663f0-c6d3-470c-93c6-d65b3c5491d0`) -> **PASS**
  - `qa.employee.a@example.com` (`CBE`): `X-Branch-Id: ALL` or `CH` -> locked to `CBE` (`0a9663f0-c6d3-470c-93c6-d65b3c5491d0`) -> **PASS**
- **Playwright Browser Acceptance (`qa/verify_executive_analytics_e2e.mjs`)**:
  - `qa.founder@example.com`, `qa.admin@example.com`, `qa.branchmanager@example.com`, `qa.employee.a@example.com`: `/dashboard` + `/analytics` loaded, `0` console errors -> **PASS**
- **SQL Reconciliation (`GET /api/v1/dashboard/overview` vs MySQL `humeen_erp`)**:
  - `CH`: `emp=29`, `proj=41`, `leads=315` -> **PASS**
  - `CBE`: `emp=20`, `proj=35`, `leads=266` -> **PASS**
  - `All Branches`: `emp=49`, `proj=76`, `leads=581` -> **PASS**
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> **PASS** (`1630` modules).
