# HUMEEN OS — Remaining Blockers

1. **`GET /api/v1/hr/analytics/overview` (HTTP 500 for non-admin roles)**:
   - Uncovered by `qa/enterprise_500_tests/test_enterprise_500.py` (`11` failures for non-Founder/Super Admin roles). `current_user.branch_id` was updated to `current_user.default_branch_id` in `backend/app/api/v1/hr_analytics.py`, and the remaining 500 cause in that endpoint needs follow-up.
2. **Vite Bundle Size**:
   - `npm run build` emits a chunk-size warning (`820.73 kB` main bundle); route-level code splitting is deferred.
3. **3 Unauthenticated Endpoint Paths in `test_enterprise_500.py`**:
   - `/leaves/my`, `/attendance/logs`, `/crm/pipelines` returned `404` instead of `401/403` because those exact URLs are not registered.
