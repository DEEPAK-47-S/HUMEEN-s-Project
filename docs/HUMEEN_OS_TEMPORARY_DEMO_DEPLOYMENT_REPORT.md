# HUMEEN OS — Final Demo Deployment Verification Report

**Date:** 2026-12-01  
**Project:** HUMEEN OS — Enterprise Unified ERP Platform  
**Git Branch:** `demo-preview`  
**Vercel Deployed Commit SHA:** `011ca27` (`dpl_5di1ShNpgaeLchJdhDmmHhPwWoK2` / `420e4b4` -> `011ca27` on `demo-preview`)  
**Railway Deployed Commit SHA:** `011ca27` (`6f72a50f-67fb-46b8-bc3e-25f2953bfea3` on `demo-preview`)  
**Security Status:** **VERIFIED & CLIENT-READY**

---

## 1. Verified Stable Demo Endpoints

| Component | Platform | URL / Identifier | Status |
| :--- | :--- | :--- | :--- |
| **Stable Frontend (Branch Preview)** | Vercel | [https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app](https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app) | **PASS** (HTTP 200, Zero SSO) |
| **Backend API Core** | Railway | [https://fastapi-backend-production-d56af28a.up.railway.app](https://fastapi-backend-production-d56af28a.up.railway.app) | **PASS** (Explicit CORS, Global Read-Only Guard) |
| **API Documentation** | Railway | [https://fastapi-backend-production-d56af28a.up.railway.app/docs](https://fastapi-backend-production-d56af28a.up.railway.app/docs) | **PASS** (FastAPI Swagger UI active) |
| **Demo Database** | Railway | `mysql:8` (`1d0ef846-a22d-41ef-9029-87dccec6e0d4`) | **ISOLATED** (Project: `HUMEEN-DEMO`, internal network) |
| **Demo Cache / Queue** | Railway | Redis (`5271f45e-875f-43a5-a90c-95be19f315df`) | **ISOLATED** (Project: `HUMEEN-DEMO`, internal network) |

---

## 2. Railway Environment & Database Isolation Evidence

- **Project:** `HUMEEN-DEMO` (`33515adb-afc6-47f5-9972-34050c2a4a8f`)
- **Service:** `fastapi-backend` (`e4621f63-c6f9-412a-afc4-cdc0b8aa522b`), connected to `DEEPAK-47-S/HUMEEN-s-Project` branch `demo-preview`.
- **Database:** Dedicated `mysql:8` container with private volume `mysql-volume` (`0d00ebc7-32b7-4098-98af-db2a905cd0b7`), accessible only via private networking.
- **No Production Sharing:** Zero shared production databases, volumes, or real employee personal records.

---

## 3. `DEMO_VIEWER` Login & Complete Read-Only API Coverage

- **Login Verification:** `POST /api/v1/auth/login` with the restricted `DEMO_VIEWER` account succeeded with **HTTP 200** and issued a session scoped to `roles: ["DEMO_VIEWER"]`.
- **Unauthenticated Access:** `GET /api/v1/employees` without a token returned **HTTP 401 Unauthorized**.
- **Total Registered API Routes Inspected:** **145** (`70` `GET` routes, `75` `POST/PUT/PATCH/DELETE` write routes).
- **Global Read-Only Enforcement:** `enforce_demo_viewer_readonly` HTTP middleware in `backend/app/main.py` intercepts all `POST`, `PUT`, `PATCH`, and `DELETE` requests for `DEMO_VIEWER` (excluding `/api/v1/auth/login` and `/api/v1/auth/refresh`) and returns **HTTP 403 Forbidden**.
- **Live Write-Block Verification (All Returned HTTP 403):**
  - `POST /api/v1/employees` -> `403`
  - `POST /api/v1/employees/preview-id` -> `403`
  - `POST /api/v1/companies` -> `403`
  - `POST /api/v1/branches` -> `403`
  - `POST /api/v1/crm/leads` -> `403`
  - `POST /api/v1/crm/leads/1/activities` -> `403`
  - `POST /api/v1/projects` -> `403`
  - `POST /api/v1/work-reports` -> `403`
  - `POST /api/v1/support/tickets` -> `403`
  - `POST /api/v1/finance/invoices` -> `403`
  - `POST /api/v1/procurement/purchase-requests` -> `403`
  - `POST /api/v1/inventory/items` -> `403`
  - `POST /api/v1/ai/workflows` -> `403`

---

## 4. CORS Verification

- **Allowlist:** Restricted exclusively to `https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app` (no broad wildcard).
- **Stable Origin Preflight (`OPTIONS /api/v1/auth/login`):** Returned **HTTP 200 OK** with `access-control-allow-origin: https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app`.
- **Unrelated Origin Preflight (`https://unrelated-test.vercel.app`):** Rejected with **HTTP 400 Bad Request** (`Disallowed CORS origin`).

---

## 5. Browser Verification Results

- **Zero Vercel SSO:** `https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app/login` loaded directly with HTTP 200 and no `sso-api` redirect.
- **No Passwordless Privileged Login:** `Founder (Deepak)` and `HR Manager (Priya)` Fast-Select buttons are completely removed.
- **Branch & Data Visibility:** Dashboard Corporate Telemetry displays `Chennai Headquarters (CH)` and `Coimbatore Branch (CBE)`. Employee directory (`/employees`) displays only synthetic `HUM-DEMO-01` with masked statutory PII (`PAN: **** | Bank: **** | Aadhaar: XXXX-XXXX-****`) and hidden registration controls.

---

## 6. Remaining Blockers

- **None.** All security, isolation, CORS, and read-only verification checks passed.
