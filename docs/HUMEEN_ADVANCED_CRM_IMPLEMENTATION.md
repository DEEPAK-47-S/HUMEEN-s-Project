# HUMEEN OS — Advanced CRM Implementation (Phase 2)

- **Existing CRM Reused:** `backend/app/api/v1/crm.py`, `backend/app/models/crm.py`, `frontend/src/pages/crm/CrmPage.tsx`
- **New Endpoints Added:**
  - `POST /api/v1/crm/leads/check-duplicate`: Normalizes phone, email, and company name to detect duplicates.
  - `POST /api/v1/crm/leads/{lead_id}/score`: Configurable 100-point scoring (`Hot`/`Warm`/`Cold` + `Qualified`/`Pending Qualification` + manual override reason).
  - `GET /api/v1/crm/reports/export`: Genuine CSV export (`text/csv`).
