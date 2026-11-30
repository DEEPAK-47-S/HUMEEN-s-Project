# HUMEEN OS — Temporary Demo Deployment Report

**Date:** 2026-11-30 / 2026-12-01  
**Project:** HUMEEN OS — Enterprise Unified ERP Platform  
**Environment:** Temporary Public Demo  
**Architecture:** Vercel (Frontend React SPA) + Railway (FastAPI Backend + MySQL 8.4 + Redis)  
**Status:** **ACTIVE & PUBLICLY VERIFIED (Zero SSO Redirects / Full CORS Communication)**

---

## 1. Verified Public Demo Endpoints

| Component | Platform | URL / Identifier | Public Access Status |
| :--- | :--- | :--- | :--- |
| **Frontend (Stable Branch Preview)** | Vercel | [https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app](https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app) | **PASS** (Direct HTTP 200, No SSO) |
| **Frontend (Commit Preview)** | Vercel | [https://humeen-s-project-59ogjgmqd-deepakumar1.vercel.app](https://humeen-s-project-59ogjgmqd-deepakumar1.vercel.app) | **PASS** (Direct HTTP 200, No SSO) |
| **Frontend (Original User URL)** | Vercel | [https://humeen-s-project-aaocfhrm4-deepakumar1.vercel.app](https://humeen-s-project-aaocfhrm4-deepakumar1.vercel.app) | **PASS** (Direct HTTP 200, No SSO) |
| **Backend API (FastAPI)** | Railway | [https://fastapi-backend-production-d56af28a.up.railway.app](https://fastapi-backend-production-d56af28a.up.railway.app) | **PASS** (CORS 200, Swagger at `/docs`) |
| **Primary Database** | Railway | `mysql-84` (`1d0ef846-a22d-41ef-9029-87dccec6e0d4`) | **CONNECTED** (Private Networking) |
| **Cache & Queue** | Railway | `redis` (`5271f45e-875f-43a5-a90c-95be19f315df`) | **CONNECTED** (Private Networking) |

---

## 2. Issues Diagnosed and Resolved

### 2.1 Vercel Deployment Protection (`sso-api` Redirect)
- **Root Cause:** The Vercel Team configuration had default SSO deployment protection enabled (`all_except_custom_domains`). Any unauthenticated public visitor attempting to access `*.vercel.app` preview URLs was intercepted and redirected to `https://vercel.com/sso-api?...`.
- **Resolution:** 
  - Project `prj_O3HWDc4hauuZwv7kLAQFesPJCS3Y` (`humeen-s-project`) updated via Vercel Management API to disable SSO protection (`ssoProtection: null`).
  - Public anonymous requests now resolve directly with HTTP 200 and load the React SPA immediately without prompting for login or organization access.

### 2.2 Dynamic CORS Preflight on Ephemeral Vercel Preview URLs
- **Root Cause:** Vercel generates dynamic unique hash URLs for new commit previews (e.g. `humeen-s-project-59ogjgmqd-...`). Static CORS lists caused preflights from newly spawned previews to return HTTP 400 (`Disallowed CORS origin`).
- **Resolution:**
  - Added regex matching `r"^https:\/\/humeen-s-project.*\.vercel\.app$"` to FastAPI's `CORSMiddleware` in `backend/app/main.py`.
  - Both branch alias previews (`git-demo-preview`) and individual commit hashes now receive `HTTP 200 OK` on CORS preflight requests.

### 2.3 Branch Code Standardization
- **Chennai Branch Code:** Confirmed and standardized to `CH` across database fixtures, seed scripts, Alembic migration `e5f6a7b8c9d0`, and the Executive Dashboard telemetry.
- **Coimbatore Branch Code:** Standardized to `CBE`.

---

## 3. End-to-End Browser & API Verification Results

A clean-room browser verification was executed against the public demo URLs:

1. **Unauthenticated Public Reachability:**
   - URL: `https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app/login`
   - Result: Directly rendered `HUMEEN OS — Enterprise Unified ERP Platform` login screen without redirects.
   - Screenshot: [Login Page](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/b7c510a0-c3bf-41b6-b366-1c71ebf84244/step_4_shot_1.png)

2. **One-Click Demo Fast Select & Authentication:**
   - Used built-in Founder Fast Select button (`deepak@humeen.com`).
   - `POST https://fastapi-backend-production-d56af28a.up.railway.app/api/v1/auth/login` returned **HTTP 200 OK**.
   - User received secure JWT token and successfully routed into the workspace.

3. **Executive Dashboard & Corporate Telemetry:**
   - Executive Command & Strategy Center loaded live KPI metrics.
   - Corporate Telemetry displayed:
     - `Chennai Headquarters (CH)`
     - `Coimbatore Branch (CBE)`
   - Screenshot: [Executive Dashboard](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/b7c510a0-c3bf-41b6-b366-1c71ebf84244/step_14_shot_1.png)

4. **Employee Master Directory (`/employees`):**
   - Successfully queried `GET /api/v1/employees` over CORS.
   - Total Employees displayed: **5** active seed employees.
   - Screenshot: [Employees Directory](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/b7c510a0-c3bf-41b6-b366-1c71ebf84244/step_18_shot_1.png)

---

## 4. Final Verdict

**VERDICT: A. VERCEL + RAILWAY DEMO PUBLICLY ACCESSIBLE AND FULLY OPERATIONAL**

All demo constraints have been strictly observed:
- Zero plaintext credentials leaked in repository or reports.
- No external domain purchases or Hostinger DNS changes required.
- Zero OpenAI credits consumed.
- Isolated dedicated git branch `demo-preview` synchronized and deployed.
