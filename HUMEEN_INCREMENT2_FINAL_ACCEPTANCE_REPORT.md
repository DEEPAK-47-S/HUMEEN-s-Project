# HUMEEN OS — Increment 2 Final Acceptance Report

- **Branch:** `demo-preview` (`21df506`; `main` untouched)
- **Live Railway Backend Tests (`POST → MySQL → GET → PATCH`):**
  - `POST /api/v1/crm/leads` (synthetic Lead with `original_source`, 5 `utm_*`, 5 social URLs): **PASS**
  - `PATCH /api/v1/crm/leads/{id}` (`original_source: "Cold Calling"` overwrite attempt): **PASS** (`original_source` remained `"Website Enquiry"` while `priority` updated to `"Urgent"`)
  - `GET /api/v1/crm/leads` round-trip: **PASS** (`original_source: "Website Enquiry"`, `utm_source: "google_qa"`, all 11 fields persisted)
  - `POST /api/v1/crm/leads/{id}/move-stage`: **PASS** (`MOVED_STAGE: True`)
  - `DEMO_VIEWER` `move-stage` RBAC: **PASS** (`403 Forbidden`)
- **Playwright E2E (`crm-workflows.spec.ts`):** **PASS** (`2 passed (26.1s)` on `desktop-chromium` + `mobile-chromium`)
- **Summary Counts:** `7 PASS`, `0 FAIL`, `0 BLOCKED`, `0 PARTIAL`.
