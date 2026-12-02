# HUMEEN OS — 63 Reports Validation Matrix

**Live Railway Verification (`c299b77`):**
- **13 CRM Reports (`GET /api/v1/crm/reports/all-13`):** `200 OK`, `count=13`. Math verified against MySQL: `total_leads=81` (`81 vs 81`), `qualified` match, `total_clients` match, `sales_revenue_report.total_proposal_value` match. Employee RBAC: `403 Forbidden`.
- **20 HR Reports (`GET /api/v1/hr/analytics/reports/all-20`):** `200 OK`, `count=20`. Math verified against MySQL: `total_employees=19` (`19 vs 19`), `active` headcount match. Employee RBAC: `403 Forbidden`.
- **30 Finance Reports (`GET /api/v1/finance/reports/all-30`):** `200 OK`, `count=30`. Separates invoiced revenue from verified received cash (`Payment`). Employee RBAC: `403 Forbidden`.
- **Trial Balance (`GET /api/v1/finance/trial-balance`):** `200 OK`, `total_debits=5000.0`, `total_credits=5000.0`, `balanced=True` (legacy single-sided `CashFlowEntry` `531000.0` reported separately).
