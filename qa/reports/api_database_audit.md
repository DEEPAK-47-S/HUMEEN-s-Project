# HUMEEN OS — API & Database Reconciliation Audit

- **Dashboard Overview (`/api/v1/dashboard/overview`, `X-Branch-Id: ALL`)** vs Direct MySQL Aggregation:
  - `total_employees`: API `25` == SQL `25` (`CH: 17` + `CBE: 8`)
  - `total_leads`: API `293` == SQL `293` (`CH: 171` + `CBE: 122`)
  - `total_projects`: API `40` == SQL `40` (`CH: 23` + `CBE: 17`)
  - `total_branches`: API `2` == SQL `2` (`CBE`, `CH`)
- **Branch Security Fix**:
  - Updated `get_branch_scope` in `backend/app/middleware/auth_middleware.py` to remove `DEMO_VIEWER` from `All Branches` (`None`) access; `All Branches` is now strictly restricted to `Founder` and `Super Admin`.
