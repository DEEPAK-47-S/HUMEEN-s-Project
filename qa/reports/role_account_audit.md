# HUMEEN OS — Role & Account Audit

- **Database**: `humeen_erp` (Local MySQL 8.4.9)
- **Total Active Users**: `27` (all with `$2b$` bcrypt password hashes; zero plaintext passwords)
  - **1 Primary Founder**: `deepak@humeen.com` (`Founder`, `CH`) — login verified (`200 OK`).
  - **13 QA Identities** (`qa.*@example.com`): `13/13` login verified (`200 OK`).
  - **13 Seeded Staff/Baseline Accounts** (`backend/seed.py`): `founder@humeen.com`, `vikram.sa@humeench.com`, `ramesh.m@humeencbe.com`, `priya.d@humeench.com`, `priya.s@humeench.com`, `murugan.s@humeencbe.com`, `arjun.v@humeench.com`, `meera.k@humeencbe.com`, `karthik.n@humeench.com`, `kavitha.r@humeench.com`, `senthil.k@humeencbe.com`, `ananya.c@humeench.com`, `demo.viewer@humeen.com`.
- **RBAC Matrix**: `qa/verify_role_matrix.py` exited with code `0` across all 13 QA roles.
