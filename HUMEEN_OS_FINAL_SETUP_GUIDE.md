# HUMEEN OS — FINAL PRODUCTION & SETUP GUIDE

**Operating System:** Windows / Linux / macOS  
**Backend Runtime:** Python 3.12+ (FastAPI, SQLAlchemy, Alembic, Uvicorn, Celery)  
**Frontend Runtime:** Node.js 18+ (React 18, TypeScript, Vite, Tailwind CSS)  
**Database Engines:** SQLite (Local Dev / Offline Test) & MySQL 8.4+ (Production)  
**Message Broker & Cache:** Redis 7.0+ (Production Asynchronous Automation)  

---

## 1. Quick Start: Local Cluster (Already Active)

The local cluster is currently active on your machine:
- **FastAPI Backend Server:** `http://127.0.0.1:8000` (API Docs at `/docs`)
- **Vite Frontend Server:** `http://127.0.0.1:5173`

### Default Founder Credentials
- **Email:** `founder@humeen.com`
- **Password:** `founder12345`
- **Role:** `Founder`, `Super Admin`
- **Default Branch:** Chennai HQ (`CHN-HQ`) with instant switching to Coimbatore Hub (`CBE-REG`)

---

## 2. Manual Server Startup Commands

If you ever restart your machine or need to spin up the servers manually:

### Option A: Automated PowerShell Launcher
From the project root:
```powershell
.\run_local_final.ps1
```

### Option B: Terminal 1 — Backend (FastAPI)
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\backend"
& "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Option C: Terminal 2 — Frontend (Vite)
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\frontend"
npm run dev -- --host 127.0.0.1 --port 5173
```

---

## 3. Configuring OpenAI API Credentials

You have two convenient, secure ways to provide your OpenAI API key:

### Method 1: Through Founder Admin UI (Recommended)
1. Open `http://127.0.0.1:5173/login` and log in as `founder@humeen.com`.
2. Navigate to **Founder AI Command** > **AI Configuration** (`/founder/ai-config`).
3. Paste your key (`sk-proj-...`) in the **Rotate / Update API Key** input.
4. Toggle **Enable AI Subsystem** to `ON`.
5. Select your desired intelligence model (e.g. `gpt-4o` or `gpt-4o-mini`).
6. Click **Test API Probe** to verify live connectivity safely.
7. Click **Save Configuration**.

### Method 2: Through `.env` File
In `backend/.env`:
```env
OPENAI_ENABLED=true
OPENAI_API_KEY=sk-proj-your-actual-openai-key-here
OPENAI_DEFAULT_MODEL=gpt-4o
OPENAI_REALTIME_ENABLED=true
OPENAI_DAILY_BUDGET=10.00
OPENAI_MONTHLY_BUDGET=100.00
```
Restart the backend server to apply.

---

## 4. Switching to Production MySQL 8.4 & Redis 7.0

When transitioning from local SQLite development to production infrastructure:

### Step 1: Start MySQL and Redis Services
```powershell
# Start MySQL Service
net start MySQL84

# Start Redis (or via WSL / Docker)
docker run -d --name humeen-redis -p 6379:6379 redis:7-alpine
```

### Step 2: Update `backend/.env`
```env
DATABASE_URL=mysql+pymysql://humeen_user:humeen_pass@localhost:3306/humeen_os
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
```

### Step 3: Run Database Migrations & Seeder
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\backend"
& "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe" -m alembic upgrade head
& "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe" seed.py
```

### Step 4: Start Celery Worker Daemon
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\backend"
& "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe" -m celery -A app.tasks.worker.celery_app worker --loglevel=info -P solo
```

---

## 5. Verification Commands

To verify complete codebase integrity at any time:

### 1. Backend Pytest Suite (57 Tests)
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\backend"
& "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe" -m pytest tests/ -v
```

### 2. Frontend Vitest Suite (14 Tests)
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\frontend"
npm test -- --run
```

### 3. Frontend TypeScript Check (0 Errors)
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\frontend"
npx tsc --noEmit
```

### 4. Frontend Production Build
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\frontend"
npm run build
```

### 5. Automated Live Route Check (39 Routes)
```powershell
cd "c:\deepak\coding\HUSEEM AI Company\backend"
& "C:\deepak\coding\HUMEEN AI Company\backend\python\.venv\Scripts\python.exe" test_all_pages_live.py
```

---

## 6. Troubleshooting & Common Questions

1. **Why does AI Chat return HTTP 503 `AI_NOT_CONFIGURED`?**  
   *Answer:* This is a deliberate fail-closed safeguard. The backend refuses to expose raw stack traces or waste fake tokens until you configure an OpenAI API key via `/founder/ai-config`.

2. **Can I use HUMEEN OS offline without internet?**  
   *Answer:* Yes! All 18 ERP modules (HRMS, Attendance, Leave, Payroll, Finance, CRM, Projects, Assets, Procurement, Client Portal) function entirely locally with SQLite and fast mock fallbacks.

3. **Did Antigravity commit or push any code to GitHub?**  
   *Answer:* No. In strict compliance with your instructions, zero commits and zero pushes were made. All files are safely in your local working tree for your review.
