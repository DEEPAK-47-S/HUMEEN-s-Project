# HUMEEN OS — Branch Switching Failure Root Cause

- **Test Script**: `qa/verify_branch_switching_e2e.mjs`
- **Observed Behavior**:
  1. Founder (`qa.founder@example.com`) logged in and `Chennai Branch (CH)` was selected across 6 routes (`/dashboard`, `/employees`, `/crm`, `/finance`, `/projects`, `/support`) with `0` console errors.
  2. On the next iteration (`Coimbatore Branch (CBE)`), `page.waitForFunction(() => document.querySelector('header select')?.options.length >= 3)` timed out after 30s (`selectOption` could not find `Coimbatore Branch (CBE)`).
- **Root Cause**: After selecting `Chennai Branch (CH)` and navigating across routes, `header select` no longer contained all 3 options (`All Branches (Consolidated)`, `CBE`, `CH`).
- **Status**: Documented as an open UI/BranchContext bug in `qa/reports/remaining_blockers.md`.
