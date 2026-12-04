# HUMEEN OS — Branch Selector Disappearance Root Cause

- **Root Cause**: `GET /api/v1/branches` in `backend/app/api/v1/companies.py` used `branch_scope = Depends(get_branch_scope)` and filtered `Branch.id == branch_scope`. When Founder/Super Admin selected `Chennai Branch (CH)`, `activeBranchId` was persisted in `localStorage` and sent as `X-Branch-Id`. On subsequent page loads, `Navbar.tsx` called `GET /api/v1/branches` with `X-Branch-Id: <CH_ID>`, causing the backend to return only `[CH]` and shrinking the dropdown to 1 branch.
- **Fix**:
  1. `backend/app/api/v1/companies.py`: `list_branches` now returns all active branches (`[CBE, CH]`) for `Founder` and `Super Admin` regardless of `X-Branch-Id`, while still restricting non-Founder/Super Admin roles to `current_user.default_branch_id`.
  2. `frontend/src/components/layout/Navbar.tsx`: Added `data-testid="global-branch-selector"` and `aria-label="Global Branch Selector"`.
- **Verification**: `node qa/verify_branch_switching_e2e.mjs` exited with code `0`:
  - `PASS scope: Chennai Branch (CH) across 6 routes`
  - `PASS scope: Coimbatore Branch (CBE) across 6 routes`
  - `PASS scope: All Branches (Consolidated) across 6 routes`
  - `Total console errors: 0`
