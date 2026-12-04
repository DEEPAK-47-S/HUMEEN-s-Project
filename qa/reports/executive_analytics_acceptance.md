# HUMEEN OS — Executive Analytics Acceptance (`demo-preview` @ `358d978`)

- **SQL Reconciliation (`GET /api/v1/dashboard/overview` vs MySQL `humeen_erp`)**:
  - `CH`: `total_employees=29`, `total_projects=41`, `total_leads=315` -> **PASS**
  - `CBE`: `total_employees=20`, `total_projects=35`, `total_leads=266` -> **PASS**
  - `All Branches`: `total_employees=49`, `total_projects=76`, `total_leads=581` -> **PASS** (exact sum `CH + CBE`)
- **Playwright E2E**:
  - `qa/verify_branch_switching_e2e.mjs`: `CH`, `CBE`, `All Branches` across 6 routes -> **PASS** (`0` console errors).
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> **PASS** (`1630` modules).
- **Artifacts**:
  - `qa/reports/executive_analytics_audit.md`
  - `qa/reports/executive_analytics_data_dictionary.md`
  - `qa/reports/executive_analytics_acceptance.md`
