# HUMEEN OS — Executive Analytics Acceptance (`demo-preview`)

- **Application Commit**: `29c04a0` (updated upon this commit)
- **Playwright 4-Role Acceptance (`qa/verify_executive_analytics_e2e.mjs`)**:
  - `qa.founder@example.com`, `qa.admin@example.com`, `qa.branchmanager@example.com`, `qa.employee.a@example.com`: `/dashboard` + `/analytics` loaded, `0` console errors, branch selector permissions verified -> **PASS**
- **Role-Specific Branch Isolation (`X-Branch-Id` Header Tampering)**:
  - `Branch Manager` and `Employee` locked to `CBE` (`0a9663f0-c6d3-470c-93c6-d65b3c5491d0`) even when sending `X-Branch-Id: ALL` or `CH` -> **PASS**
- **SQL Reconciliation (`GET /api/v1/dashboard/overview` vs MySQL `humeen_erp`)**:
  - `CH`: `emp=29`, `proj=41`, `leads=315` -> **PASS**
  - `CBE`: `emp=20`, `proj=35`, `leads=266` -> **PASS**
  - `All Branches`: `emp=49`, `proj=76`, `leads=581` -> **PASS**
- **Visual & Interactive Tooltip Gap (`qa/verify_executive_analytics_visual_e2e.mjs`)**:
  - `Founder Exclusive Analytics` heading on `/dashboard` timed out after 15s (`FAIL` — `FounderAnalyticsPanel` route/render alignment and interactive chart hover tooltips remain to be completed).
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> **PASS** (`1630` modules).
