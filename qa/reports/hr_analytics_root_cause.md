# HUMEEN OS — HR Analytics HTTP 500 Root Cause

- **Endpoint**: `GET /api/v1/hr/analytics/overview` (`backend/app/api/v1/hr_analytics.py`)
- **Root Causes**:
  1. `current_user.branch_id` did not exist on `User` (actual column is `current_user.default_branch_id`).
  2. `AttendanceRecord.employee` and `LeaveApplication.employee` relationship attributes did not exist on those models, causing `AttributeError` when filtering by `branch_id` for non-admin roles.
  3. `get_hr_overview` lacked `require_roles(...)`, allowing unauthorized roles to trigger the query before RBAC rejection.
- **Fix**:
  1. Added `Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Branch Manager"]))`.
  2. Replaced `AttendanceRecord.employee` and `LeaveApplication.employee` with explicit `join(Employee, ... == Employee.id)`.
- **Verification**: `pytest qa/enterprise_500_tests/test_enterprise_500.py` -> `503 passed in 19.22s` (`0` failed).
