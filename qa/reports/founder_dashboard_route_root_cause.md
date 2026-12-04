# HUMEEN OS — Founder Dashboard Route & Render Root Cause

- **Inspected Files**:
  - `frontend/src/pages/DashboardPage.tsx`: Imports `FounderAnalyticsPanel` and renders `<FounderAnalyticsPanel />` when `activeRoleView === 'Founder'` (`roles.includes('Founder') || roles.includes('Super Admin')`).
  - `frontend/src/components/dashboard/FounderAnalyticsPanel.tsx`: Renders `Founder Exclusive Analytics & Historical As-Of Timeline` (`<h2>`, line 175) with `Daily` / `Monthly` / `Yearly`, branch selector, date/time pickers, `CSV / Excel` export, and `Print / PDF`.
- **Observed E2E Diagnostic (`qa/verify_executive_analytics_visual_e2e.mjs`)**:
  - `H2s: []` on `/dashboard` after `page.goto('/dashboard')`, causing `Founder Exclusive Analytics` to time out after 15s.
- **Status**: Documented for follow-up; `demo-preview` remains clean and `main` is untouched.
