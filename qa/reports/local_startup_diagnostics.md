# HUMEEN OS — Local Startup Diagnostics

- **OS:** Windows 11 | **Python:** `3.12.10` | **Node:** `v24.13.0` | **Docker:** Not installed
- **Backend Virtualenv:** `backend/.venv` exists (`True`)
- **Frontend Dependencies:** `frontend/node_modules` exists (`True`)
- **Ports:** `8000` (free), `5173` (free), `3306` (closed — no local MySQL 8.4 Windows service installed/running)
- **Root Cause of Local Backend Startup Failure:**
  1. Global `python` lacks `sqlalchemy` (must use `backend\.venv\Scripts\python.exe`).
  2. No local MySQL 8.4 server is running on `127.0.0.1:3306`, and `session.py` strictly enforces `mysql+pymysql://...` (MySQL 8.4 only).
- **Resolution:** Local unit/schema checks use `backend\.venv\Scripts\python.exe`; full MySQL 8.4 integration & Alembic migrations run in GitHub Actions CI (`QA MySQL & Playwright E2E`) and against the live Railway MySQL 8.4 instance.
