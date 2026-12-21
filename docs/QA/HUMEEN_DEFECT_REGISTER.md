# HUMEEN OS — Defect Register

| Defect ID | Area | Severity | Root Cause | Fix & Commit | Status |
|---|---|---|---|---|---|
| DEF-QA-01 | Railway Startup | P0 | Missing `get_branch_scope` import in `hrms.py` | Imported `get_branch_scope` (`57f9d59`) | VERIFIED_FIXED |
| DEF-QA-02 | `/crm/reports/summary` | P1 | Unguarded optional `Lead.location`/`LeadMeeting`/`Proposal` queries | Added safe guards (`cc83b7c`) | VERIFIED_FIXED |
| DEF-QA-03 | `/employees` Wizard | P2 | Branch dropdown showed all branches | Filtered to `CH` & `CBE` (`3c0a1ae`) | VERIFIED_FIXED |
| DEF-QA-04 | `/support` Table | P2 | Tickets table lacked horizontal scroll | Wrapped in `overflow-x-auto` (`37b7734`) | VERIFIED_FIXED |
| DEF-QA-05 | `Backend MySQL 8.4 CI` | P1 | Pre-existing fixture/user lookup failures in legacy test files | Timeout fixed (`707ea2b`), legacy test fixes pending | OPEN |
