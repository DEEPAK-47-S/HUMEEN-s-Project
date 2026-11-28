# HUMEEN OS — FREE-TIER CLOUD DEPLOYMENT GUIDE

This guide details how to deploy **HUMEEN OS** on a free/budget tier without purchasing a custom domain:
- **Frontend:** Cloudflare Pages (Free, unlimited bandwidth, global CDN, `*.pages.dev`)
- **Backend:** Railway (FastAPI, Python runtime)
- **Database:** Railway MySQL Service (or free Aiven/PlanetScale)
- **Redis / Cache:** Upstash Redis (Free 250MB, 500K commands/month, `rediss://` TLS)
- **Celery Worker:** Optional background task runner (on Railway or local worker)

---

## 1. Architecture & Free Tier Boundaries

```
[ Browser / Mobile Client ]
            │
            ▼
[ Cloudflare Pages (Frontend) ] -> https://humeen-os.pages.dev
            │
            ▼ REST API calls via HTTPS
[ Railway FastAPI (Backend) ]   -> https://humeen-backend.up.railway.app
      │                │
      ▼                ▼
[ Railway MySQL ]   [ Upstash Redis (TLS) ]
(ERP Database)      (Session Cache & Queue)
```

> [!WARNING]
> **Free Tier Limitations:**
> 1. **Railway Inactivity Sleep:** Free tier instances sleep after periods of inactivity. The first API request after sleep may take 20–40 seconds to wake up.
> 2. **Celery Worker:** Running a continuous Celery worker process 24/7 consumes additional memory/compute credits. For demo purposes, the API and database run smoothly without an active worker; background tasks will simply remain queued.
> 3. **OpenAI API:** Requires active billing balance on OpenAI (\$5 credit). Free tier hosting does not include OpenAI API calls.

---

## 2. Step 1: Deploy Backend to Railway

1. Sign up / Log in to [Railway.app](https://railway.com/).
2. Click **New Project** → **Deploy from GitHub repo** (select your `HUMEEN-s-Project` repository) OR use Railway CLI.
3. In Project Settings:
   - **Root Directory:** Set to `backend`
   - **Build Command:** `pip install -r requirements.txt` (or handled automatically via `backend/railway.toml`)
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`
4. Add a Database to the Project:
   - Click **+ New** → **Database** → **Add MySQL**.
   - Copy the internal MySQL URL (e.g. `mysql+pymysql://root:pass@mysql.railway.internal:3306/railway`).
5. Add Environment Variables in Railway Backend Service:
   - `DATABASE_URL`: Your Railway MySQL connection string
   - `JWT_SECRET`: Random 64-char string
   - `OPENAI_API_KEY`: Your OpenAI API key
   - `OPENAI_ENABLED`: `true`
   - `CORS_ORIGINS`: `https://*.pages.dev,http://localhost:5173`
   - `ENVIRONMENT`: `production`
6. Click **Generate Domain** under Networking (e.g. `https://humeen-os-api.up.railway.app`).

---

## 3. Step 2: Deploy Frontend to Cloudflare Pages

1. Log in to the [Cloudflare Dashboard](https://dash.cloudflare.com/).
2. Navigate to **Compute (Workers) > Workers & Pages** → **Create application** → **Pages**.
3. Connect your GitHub repository:
   - **Project Name:** `humeen-os` (will generate `https://humeen-os.pages.dev`)
   - **Framework Preset:** `Vite`
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
4. Add Environment Variable:
   - `VITE_API_BASE_URL`: Your Railway backend domain (e.g. `https://humeen-os-api.up.railway.app/api/v1`)
5. Click **Save and Deploy**.
   - Cloudflare Pages will build and deploy the React application.
   - SPA routing is preserved via `frontend/public/_redirects` (`/* /index.html 200`).

---

## 4. Step 3: Database Migration on Railway MySQL

Once Railway MySQL is active, execute Alembic migrations:
```bash
railway run alembic upgrade head
railway run python seed.py
```
This provisions all 78 tables and sets up the demo multi-branch seed accounts (`founder@humeen.com`, `priya.d@humeen.com`).
