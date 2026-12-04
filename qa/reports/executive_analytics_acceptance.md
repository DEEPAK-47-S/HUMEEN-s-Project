# HUMEEN OS — Executive Analytics Acceptance (`demo-preview`)

- **Application Commit Tested**: `25add02` (latest HEAD updated upon this commit)
- **Playwright Browser Acceptance (`qa/verify_executive_analytics_e2e.mjs`)**:
  - `qa.founder@example.com`: `/dashboard` + `/analytics` loaded, `CH` -> `CBE` -> `All Branches` switched, `selector_enabled=true`, `console_errors=0` -> **PASS**
  - `qa.admin@example.com`: `/dashboard` + `/analytics` loaded, `selector_enabled=true`, `console_errors=0` -> **PASS**
  - `qa.branchmanager@example.com`: `/dashboard` + `/analytics` loaded, `selector_enabled=false`, `console_errors=0` -> **PASS**
  - `qa.employee.a@example.com`: `/dashboard` + `/analytics` loaded, `selector_enabled=false`, `console_errors=0` -> **PASS**
- **SQL Reconciliation (`GET /api/v1/dashboard/overview` vs MySQL `humeen_erp`)**:
  - `CH`: `total_employees=29`, `total_projects=41`, `total_leads=315` -> **PASS**
  - `CBE`: `total_employees=20`, `total_projects=35`, `total_leads=266` -> **PASS**
  - `All Branches`: `total_employees=49`, `total_projects=76`, `total_leads=581` -> **PASS**
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> **PASS** (`1630` modules).
