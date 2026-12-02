# HUMEEN OS — Increment 4 Final Acceptance Report

- **Branch:** `demo-preview` (`9f4d937` + closure commit; `main` untouched)
- **Database Migration:** `j6d7e8f9a0b1_increment4_crm_proposals.py` (revises `i5c6d7e8f9a0`)

## Evidence Matrix

| Requirement | Evidence | Status |
| :--- | :--- | :--- |
| Proposal Creation & Server Calculation | `POST /api/v1/crm/proposals` → `final_amount: 106200.0`; tampered negative discount → `422` | **PASS** |
| Proposal PDF Visual & Binary | `GET /api/v1/crm/proposals/{id}/pdf` → `200 OK`, `application/pdf`, `%PDF-`, rendered `1191×1684` PNG visually verified | **PASS** |
| Customer 360° Populated Integration | Linked Project `b3f76201-9a74-469d-9606-2f11ddfbdb6d` + Proposal → `GET /clients/{cid}/360` returned `C360_PROJECTS: 1`, `C360_PROPOSALS: 1`, `MATCH_PROJ: True` | **PASS** |
| RBAC: Sales Manager / Employee / Client / DEMO_VIEWER | `Sales Manager` → `200`; `Employee`, `Client`, `DEMO_VIEWER` → `403` | **PASS** |
| Playwright E2E (`crm-workflows.spec.ts`) | `desktop-chromium` (`37.8s`) & `mobile-chromium` (`36.5s`) → `2 passed (40.3s)`, exit code `0` (verifies Proposal creation, `.pdf` download with `%PDF-` header, and `Customer 360°` modal) | **PASS** |
