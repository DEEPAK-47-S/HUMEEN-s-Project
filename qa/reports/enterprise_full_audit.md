# HUMEEN OS — Enterprise Full Audit (Local MySQL 8.4)

- **Branch:** `demo-preview`
- **Commit:** `fe83443`
- **Database:** Local MySQL 8.4.9 (`127.0.0.1:3306/humeen_erp`, Alembic revision `l8f9a0b1c2d3`)
- **Backend:** FastAPI (`http://127.0.0.1:8000`)
- **Frontend:** Vite + React (`http://127.0.0.1:5173`)

## Verified Results
1. **Database & Seed**:
   - `branches`: 2 active branches (`CBE` Coimbatore Branch, `CH` Chennai Branch)
   - `users`: 27 active users (14 initial + 13 seeded staff/baseline accounts)
   - `employees`: 13, `projects`: 4, `invoices`: 5, `payments`: 1, `leads`: 5
2. **All-Role Login & Branch Scoping**:
   - 13/13 QA accounts logged in via `/api/v1/auth/login` and returned expected branch scoping.
   - `qa/verify_role_matrix.py`: exited with code 0; all 13 roles matched expected RBAC HTTP status codes (200/403).
3. **Playwright Browser Verification**:
   - `qa/inspect_console_and_3routes.mjs` against `http://127.0.0.1:5173`: exited with code 0.
   - `/crm`, `/projects`, `/work-reports`, `/companies`, `/employees`, `/attendance`, `/finance` all loaded with `0` console errors.
