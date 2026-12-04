# HUMEEN OS — Two-Branch Architecture Audit

- **Verified Branches in `humeen_erp`**:
  1. `CBE` — Coimbatore Branch (`0a9663f0-c6d3-470c-93c6-d65b3c5491d0`, `is_active=1`)
  2. `CH` — Chennai Branch (`744a5da1-9f4b-4540-bacc-af5974d20f4e`, `is_active=1`)
- **Deduplication**: Removed duplicate `CH` branch created by `backend/seed.py` after reassigning foreign keys.
- **Role-Based Branch Scoping**:
  - Founder, Super Admin, Demo Viewer: `['CBE', 'CH']`
  - Branch Manager, HR Manager, Project Manager, Team Lead, Employee A, Employee B: `['CBE']`
  - Finance Manager, Sales Manager, Client A, Client B: `['CH']`
