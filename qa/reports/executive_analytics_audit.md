# HUMEEN OS — Executive Analytics Audit (`demo-preview` @ `358d978`)

- **Existing Frontend Pages**:
  - `frontend/src/pages/DashboardPage.tsx` (`/dashboard`)
  - `frontend/src/pages/analytics/AnalyticsPage.tsx` (`/analytics`)
  - `frontend/src/components/layout/Navbar.tsx` (`data-testid="global-branch-selector"`)
- **Existing Backend Endpoints (`backend/app/api/v1/dashboard.py`)**:
  - `GET /api/v1/dashboard/overview` (branch-scoped via `get_branch_scope`)
  - `GET /api/v1/dashboard/founder-analytics` (Founder/Super Admin executive analytics)
- **Verified Capabilities**:
  - Global branch selector (`All Branches (Consolidated)`, `CBE`, `CH`) persists across routes and updates API `X-Branch-Id` headers.
  - `total_employees`, `total_projects`, `total_leads`, `open_tickets`, `total_receivables`, `operating_cash` are backed by live MySQL 8.4 queries.
- **Known Limitations**:
  - Full 5-year historical coverage is present for `invoices` (`2022-01` to `2026-11`) and `payments` (`2022-02` to `2026-11`); `leads`, `projects`, and `support_tickets` have shorter synthetic/baseline ranges.
