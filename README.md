# HUMEEN OS — Enterprise ERP & OpenAI AI Agent Platform

> Unified Enterprise Resource Planning (ERP), CRM, Multi-Branch Management, and Autonomous OpenAI Multi-Agent Platform for Humeen Technologies.

---

## 🏛 Architecture Overview

- **Backend**: Python 3.12+ + FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, MySQL 8.4 LTS (InnoDB, strict UUIDs, decimal currency, PyMySQL).
- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS (Strict White & Blue enterprise theme).
- **AI & Voice**: OpenAI Python SDK & Agents SDK (Founder Orchestrator + 7 Specialists) + OpenAI Realtime API (WebRTC) for Tamil/English/Tanglish voice assistance.
- **Automation & Background Tasks**: Redis 7+ + Celery + Celery Beat + WebSockets.
- **Branches Supported**: Multi-branch architecture with `Chennai Branch` (`CHN`) and `Coimbatore Branch` (`CBE`), featuring Founder universal switcher and employee branch isolation.

---

## 🚀 Modules Status

- [x] **Phase 0**: Requirements Traceability Matrix, MySQL 8.4 ERD, RBAC Security Matrix & Multi-Agent Architecture.
- [x] **Phase 1**: Monorepo Architecture, Docker Compose, JWT Access/Refresh Rotation, RBAC & Multi-Branch Isolation.
- [x] **Phase 2**: CRM (8-stage pipeline, atomic Lead to Client conversion) & Project Management (tasks, dependencies, Kanban, Gantt, DWR).
- [x] **Phase 3**: HRMS, ATS Recruitment, Biometric & Web Clock Attendance, Transactional Leaves, and Performance Appraisals.
- [ ] **Phase 4**: Payroll (PF/ESI/TDS) & Finance (Double-entry accounting, GST invoices, P&L, Balance Sheet).
- [ ] **Phase 5**: Operations (Procurement, Assets, Inventory, Client Portal, Support).
- [ ] **Phase 6**: OpenAI Multi-Agent Orchestrator & Autonomous Specialists.
- [ ] **Phase 7**: Multilingual Voice Assistant (Tamil, English, Tanglish via WebRTC) & Background Automation.
- [ ] **Phase 8**: Full QA, Vitest/Playwright, Staging & Production Deployment.

---

## 🛠 Local Setup & Running

### 1. Backend Setup
```bash
cd backend
python -m venv .venv
# Activate virtual environment
# Windows: .venv\Scripts\activate | Unix: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python seed.py
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 3. Docker Compose (Full Stack)
```bash
docker-compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API Docs: `http://localhost:8000/docs`
- MySQL 8.4: `localhost:3306`
- Redis: `localhost:6379`

---

## 🔐 Security & Credentials Configuration

In accordance with enterprise security standards:
- Passwords are **never** hardcoded or published in documentation or version control.
- Initial development setup requires configuring `SEED_ADMIN_PASSWORD` in your local `backend/.env` file before executing `python seed.py`.
- In production environments, database seeding requires explicit administrative credentials passed securely through runtime secret managers.
- Always rotate all credentials before staging or production deployment.

## Latest Verified Release (`main` / `demo-preview`)

- **Live Web App**: `https://humeen-os.vercel.app`
- **Architecture**: React + TypeScript + Vite | FastAPI + SQLAlchemy | MySQL 8.4 (`humeen_erp`) | Redis + WebSockets
- **Two-Branch Scoping**: `CH` (Chennai Branch) & `CBE` (Coimbatore Branch), plus virtual `All Branches` consolidated view for `Founder` and `Super Admin`
- **Features**:
  - **Executive Analytics Dashboard** (`FounderAnalyticsPanel` + Light/Dark Glassmorphism + Interactive Trend Tooltips + CSV/Excel & Print/PDF Export)
  - **Super Admin Data Feeding** (`Settings → Data Feeding`, 2-year/5-year synthetic demo data with per-batch rollback)
  - **Role-Based Access Control (RBAC)** across 11 roles and 27 verified accounts
- **Hostinger VPS Deployment**: Ready in `deploy/hostinger/` (`nginx.conf`, `api.service`, `setup-server.sh`, `backup-mysql.sh`, `.env.production.example`)
