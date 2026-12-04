# HUMEEN OS — Remaining Blockers

- **Resolved**:
  - `GET /api/v1/hr/analytics/overview` HTTP 500 fixed (`require_roles` + explicit `Employee` joins).
  - `3` unauthenticated endpoint paths updated to real registered routes (`/leaves/applications`, `/attendance/records`, `/crm/pipeline`).
  - `qa/enterprise_500_tests/test_enterprise_500.py`: `503 passed in 19.22s`, `0` failed, `0` skipped.
- **Remaining**:
  - Vite bundle size warning (`820.73 kB` main chunk); route-level code splitting is deferred.
