# HUMEEN OS — Final E2E Results

**Branch:** `demo-preview` (`main` untouched)  
**Railway Backend:** `https://fastapi-backend-production-d56af28a.up.railway.app` (`c299b77` `[SUCCESS]`)  
**Vercel Frontend:** `https://humeen-s-project-git-demo-preview-deepakumar1.vercel.app`

## 1. Consolidated Playwright E2E (`desktop-chromium` & `mobile-chromium`)
Command: `npx playwright test qa/playwright/tests/crm-workflows.spec.ts qa/playwright/tests/hrm-workflows.spec.ts qa/playwright/tests/projects-workflows.spec.ts qa/playwright/tests/portals-finance.spec.ts`
- **Result:** `7 passed, 1 flaky (passed on retry #1 in 21.9s)` — **8/8 passing, exit code 0** (`1.5m` total).
  - `crm-workflows.spec.ts` (`desktop-chromium`, `mobile-chromium`): **PASS**
  - `hrm-workflows.spec.ts` (`desktop-chromium`, `mobile-chromium`): **PASS**
  - `projects-workflows.spec.ts` (`desktop-chromium`, `mobile-chromium`): **PASS**
  - `portals-finance.spec.ts` (`desktop-chromium`, `mobile-chromium`): **PASS**

## 2. Live Railway API & Security Verification (`c299b77`)
- **63 Reports:** `CRM=200(13)`, `HR=200(20)`, `FIN=200(30)` — **PASS**
- **Employee 403 RBAC:** `CRM13=403`, `HR20=403`, `FIN30=403`, `Journal=403`, `Exit=403`, `Other Employee 360°=403` — **PASS**
- **Finance Double-Entry:** Unbalanced `422`, Balanced `200` (`5000.0 == 5000.0`), Duplicate `409`, Trial Balance `200` (`balanced=True`) — **PASS**
