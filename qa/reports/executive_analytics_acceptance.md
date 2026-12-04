# HUMEEN OS — Executive Analytics Acceptance (`demo-preview` @ `e311219`)

- **Reused & Audited**:
  - `frontend/src/pages/DashboardPage.tsx` (`/dashboard`)
  - `frontend/src/pages/analytics/AnalyticsPage.tsx` (`/analytics`)
  - `frontend/src/components/layout/Navbar.tsx` (`data-testid="global-branch-selector"`)
- **Playwright Browser Acceptance (`qa/verify_executive_analytics_e2e.mjs`)**:
  - Founder (`qa.founder@example.com`): `/dashboard` + `/analytics` loaded, switched `CH` -> `CBE` -> `All Branches (Consolidated)`, `0` console errors, screenshot `qa/screenshots/exec_dashboard_founder.png`.
  - Employee (`qa.employee.a@example.com`): `global-branch-selector` is disabled (`true`).
- **SQL Reconciliation (`GET /api/v1/dashboard/overview` vs MySQL `humeen_erp`)**:
  - `CH`: `emp=29`, `proj=41`, `leads=315` -> **PASS**
  - `CBE`: `emp=20`, `proj=35`, `leads=266` -> **PASS**
  - `All Branches`: `emp=49`, `proj=76`, `leads=581` -> **PASS** (exact `CH + CBE` sum)
- **Frontend Build**: `npm run build` (`tsc && vite build`) -> **PASS** (`1630` modules).
