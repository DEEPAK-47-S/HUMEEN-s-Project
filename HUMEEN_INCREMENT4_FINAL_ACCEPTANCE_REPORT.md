# HUMEEN OS — Increment 4 Final Acceptance Report

- **Branch:** `demo-preview` (`b1acb40` + final audit commit; `main` untouched)
- **Database Migration:** `j6d7e8f9a0b1_increment4_crm_proposals.py` (revises `i5c6d7e8f9a0`)

## Evidence Matrix

| Requirement | Evidence | Status |
| :--- | :--- | :--- |
| Proposal Creation & Server Calculation | `POST /api/v1/crm/proposals` → `final_amount: 106200.0`; tampered negative discount → `422` | **PASS** |
| Proposal PDF Visual & Binary | `GET /api/v1/crm/proposals/{id}/pdf` → `200 OK`, `application/pdf`, `%PDF-`, rendered `1191×1684` PNG visually verified | **PASS** |
| Customer 360° API & Modal | `GET /api/v1/crm/clients/{cid}/360` → `200 OK` (`PROPOSALS: 1`) + `360° View` modal in `CrmPage.tsx` | **PASS** |
| RBAC: Sales Manager | `POST /proposals` → `200 OK` | **PASS** |
| RBAC: Employee / Client / DEMO_VIEWER | `POST /proposals` → `403 Forbidden` for all three | **PASS** |
| Playwright E2E (`crm-workflows.spec.ts`) | `desktop-chromium` (`36.0s`) & `mobile-chromium` (`36.8s`) → `2 passed (39.3s)`, exit code `0` | **PASS** |
