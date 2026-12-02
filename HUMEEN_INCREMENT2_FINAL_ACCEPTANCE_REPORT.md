# HUMEEN OS — Increment 2 Final Acceptance Report

- **Branch:** `demo-preview` (`6bd8daa`; `main` untouched)
- **Live Railway Backend Tests:**
  - `POST /api/v1/crm/leads` (synthetic Lead): **PASS** (`491b2251-7197-40fe-9f4f-8deaaf09c690`)
  - `PATCH /api/v1/crm/leads/{id}` (`original_source` overwrite attempt): **PARTIAL** — `original_source` excluded on `PATCH`, but `LeadCreate`/`LeadResponse` schema needs `original_source` & `utm_*` fields exposed.
  - `POST /api/v1/crm/leads/{id}/move-stage`: **PASS** (`MOVED_STAGE: True` to `eedf1c57-f05e-42bb-a52d-ad9097f98042`)
  - `DEMO_VIEWER` `move-stage` RBAC: **PASS** (`403 Forbidden`)
- **Playwright E2E (`crm-workflows.spec.ts`):** **PASS** (`2 passed (26.1s)` on `desktop-chromium` + `mobile-chromium`)
- **Summary Counts:** `6 PASS`, `0 FAIL`, `0 BLOCKED`, `1 PARTIAL` (`LeadCreate`/`LeadResponse` `original_source` + `utm_*` schema exposure).
