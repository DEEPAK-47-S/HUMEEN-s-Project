# HUMEEN OS — Remaining Blockers

- **Branch Switching UI (`qa/verify_branch_switching_e2e.mjs`)**: After selecting `Chennai Branch (CH)` and navigating across 6 routes, `header select` no longer has 3 options (`All Branches`, `CBE`, `CH`) on subsequent navigation, causing `Coimbatore Branch (CBE)` selection to time out.
- **Vite Bundle Size**: `npm run build` emits a chunk-size warning (`820.54 kB` main bundle); code-splitting is deferred.
- **Full Interactive CRUD & 24-Module Control Click-Through**: Only API-level CRUD/RBAC (`200` pytest tests) and 7-route console checks were executed; full 24-module UI CRUD click-through remains deferred.
