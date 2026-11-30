# HUMEEN OS — Public Demo Security Hardening & Acceptance Report

**Date:** 2026-12-01  
**Project:** HUMEEN OS — Enterprise Unified ERP Platform  
**Target Architecture:** Vercel (Frontend React SPA) + Railway (FastAPI Backend + MySQL 8.4 + Redis)  
**Deployed Commit SHA:** `24c8f970163b77b10a42fab1bef34e95a9ef0275`  
**Git Branch:** `demo-preview` (synchronised with `main`)  
**Security Status:** **STRICTLY HARDENED, ISOLATED & VERIFIED**

---

## 1. Verified Stable Demo Endpoints

| Component | Platform | URL / Identifier | Security & Access Status |
| :--- | :--- | :--- | :--- |
| **Stable Frontend (Branch Preview)** | Vercel | [https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app](https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app) | **PASS** (Zero SSO challenge, clean login page) |
| **Backend API Core** | Railway | [https://fastapi-backend-production-d56af28a.up.railway.app](https://fastapi-backend-production-d56af28a.up.railway.app) | **PASS** (Explicit CORS allowlist, RBAC protected) |
| **API Documentation** | Railway | [https://fastapi-backend-production-d56af28a.up.railway.app/docs](https://fastapi-backend-production-d56af28a.up.railway.app/docs) | **PASS** (FastAPI Swagger UI active) |
| **Demo Database** | Railway | `mysql:8` on service `1d0ef846-a22d-41ef-9029-87dccec6e0d4` | **ISOLATED** (Project: `HUMEEN-DEMO`, internal network) |
| **Demo Queue / Cache** | Railway | Redis on service `5271f45e-875f-43a5-a90c-95be19f315df` | **ISOLATED** (Project: `HUMEEN-DEMO`, internal network) |

---

## 2. Security Corrections Executed

### 2.1 Complete Removal of Public Privileged Fast-Select
- **Action:** Removed `Founder (Deepak)` and `HR Manager (Priya)` Fast-Select buttons and underlying `quickLogin` handler from `frontend/src/pages/LoginPage.tsx`.
- **Verification:** An unauthenticated visitor now only sees:
  - Corporate email input (`Work Email Address`)
  - Password input (`Password`)
  - `Sign In to Workspace` button
  - Compliance notice: `"Standard corporate credentials required for workspace entry."`
- **Result:** No unauthenticated user can obtain Founder, Super Admin, HR, or Finance access with one click.
- **Evidence:** [Clean Login Page Screenshot](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/d407e9ad-e591-4440-a713-b21f6e23344c/step_6_shot_1.png)

### 2.2 Restricted Demo Access Path (`DEMO_VIEWER` Role & Backend Guards)
- **Role Created:** `DEMO_VIEWER` provisioned with strictly read-only capabilities.
- **Backend RBAC Guard:** Modified `backend/app/middleware/auth_middleware.py`:
  - Intercepts requests from `DEMO_VIEWER` and strictly blocks any action requiring privileged roles (`Founder`, `Super Admin`, `HR Manager`, `Finance Manager`, `Sales Manager`, `Branch Manager`).
  - Tested: Attempting `POST /api/v1/employees`, `POST /api/v1/companies`, or `GET /api/v1/ai/workflows` immediately returns `HTTP 403 Forbidden` (`detail: Access denied: DEMO_VIEWER account has restricted read-only permissions`).
  - Unauthenticated access to protected routes returns `HTTP 401 Unauthorized` (`detail: Not authenticated`).
- **UI Guard:** In `frontend/src/pages/EmployeesPage.tsx`, the `New Employee Master Registration` button is explicitly hidden for unauthorized users including `DEMO_VIEWER`.
- **Synthetic Demo User:** `demo.viewer@humeen.com` seeded with mock profile (`HUM-DEMO-01`). Zero real employee personal records or production secrets exist in the account.

### 2.3 Railway Environment and Database Isolation Audit
- **Project Scope Verified:** The demo backend and databases reside inside Railway project `HUMEEN-DEMO` (`33515adb-afc6-47f5-9972-34050c2a4a8f`).
- **Git Source Verified:** Service `fastapi-backend` (`e4621f63-c6f9-412a-afc4-cdc0b8aa522b`) is connected exclusively to branch `demo-preview` of repo `DEEPAK-47-S/HUMEEN-s-Project`.
- **Database Scope Verified:** 
  - Database service is a dedicated `mysql:8` container attached to volume `mysql-volume` (`0d00ebc7-32b7-4098-98af-db2a905cd0b7`).
  - Only exposed to internal private networking (`mysql.railway.internal`).
  - No connection exists to any production databases or real company infrastructure.
- **Redis Scope Verified:** Redis service `5271f45e-875f-43a5-a90c-95be19f315df` is private to `HUMEEN-DEMO`.

### 2.4 Tightened CORS Configuration
- **Action:** Replaced wildcard regex `r"^https:\/\/humeen-s-project.*\.vercel\.app$"` in `backend/app/main.py` with an explicit allowlist:
  ```python
  allowed_origins = [
      "https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app",
      "https://humeen-s-project-59ogjgmqd-deepakumar1.vercel.app",
      "https://humeen-s-project-aaocfhrm4-deepakumar1.vercel.app",
      "https://humeen-s-project-deepakumar1.vercel.app",
      "https://humeen-s-project.vercel.app",
      "http://localhost:5173",
      "http://127.0.0.1:5173",
  ]
  ```
- **Tested:** 
  - Origin `https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app` receives `HTTP 200 OK` on preflight `OPTIONS`.
  - Arbitrary origins (e.g. `https://arbitrary-attacker.vercel.app`) receive `HTTP 400 Bad Request` (`Disallowed CORS origin`).

### 2.5 Vercel Deployment Protection Scope
- **Scope Confirmed:** Project `prj_O3HWDc4hauuZwv7kLAQFesPJCS3Y` (`humeen-s-project`) has `ssoProtection: null`.
- **Tenant Scope:** This applies exclusively to the `humeen-s-project` repository. No other Vercel projects under the account were affected or altered.

---

## 3. Live Browser Verification & Test Evidence

All browser interactions were captured by an independent subagent:

1. **Clean Login Page (No Fast Select, No SSO Redirect):**
   - URL: `https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app/login`
   - Result: Renders clean workspace login form. Zero redirection to `sso-api`.
   - Evidence: [step_6_shot_1.png](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/d407e9ad-e591-4440-a713-b21f6e23344c/step_6_shot_1.png)

2. **Rejection of Invalid Credentials:**
   - Attempted: `visitor@example.com` / `WrongPassword`
   - Result: HTTP 401 with alert `"Incorrect email or password"`.

3. **Restricted `DEMO_VIEWER` Session & Branch Telemetry:**
   - Authenticated as `demo.viewer@humeen.com`.
   - Branch locked to `Chennai Branch (CH) Assigned`.
   - Corporate Telemetry on Dashboard properly renders:
     - `Chennai Headquarters (CH)`
     - `Coimbatore Branch (CBE)`
   - Evidence: 
     - [Dashboard Overview Screenshot](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/d407e9ad-e591-4440-a713-b21f6e23344c/step_14_shot_1.png)
     - [Corporate Telemetry Screenshot](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/d407e9ad-e591-4440-a713-b21f6e23344c/step_16_shot_1.png)

4. **Employee Master Directory & Data Masking:**
   - Navigated to `/employees`.
   - Displays synthetic record `HUM-DEMO-01` (`Demo Viewer`).
   - PII fields masked per regulation (`PAN: **** | Bank: **** | Aadhaar: XXXX-XXXX-****`).
   - Registration button hidden for unauthorized roles.
   - Evidence: [Employee Directory Screenshot](file:///C:/Users/skdee/.gemini/antigravity/brain/c0c0e272-b827-489d-8344-600334f5cf91/browser_evidence/d407e9ad-e591-4440-a713-b21f6e23344c/step_18_shot_1.png)

---

## 4. Final Security Clearance Verdict

**VERDICT: ACCEPTED & CLIENT-READY**

- Public passwordless Founder login: **PERMANENTLY REMOVED**
- Restricted Demo Viewer role (`DEMO_VIEWER`): **ACTIVE & BACKEND-ENFORCED**
- Railway Environment: **CONFIRMED ISOLATED TO HUMEEN-DEMO**
- CORS Allowlist: **STRICTLY LOCKED TO HUMEEN PROJECT ORIGINS**
- Zero plain-text credentials or API secrets in Git history.
- Zero OpenAI credits consumed.
