# HUMEEN OS — Demo Data Generation & Data Feeding Report

- **Backend Service**: `backend/app/services/data_feeding_service.py`
- **API Router**: `backend/app/api/v1/data_feeding.py` (`/api/v1/data-feeding/*`)
- **RBAC**: Restricted to `Super Admin` and `Founder` (`Employee` tested -> `403 Forbidden`).
- **Lifecycle Verified**:
  1. `POST /api/v1/data-feeding/preview` (5-year, `BOTH`) -> `200 OK` (`total_estimated: 638`)
  2. `POST /api/v1/data-feeding/dry-run` (2-year, `CH`) -> `200 OK` (`VALIDATED`)
  3. `POST /api/v1/data-feeding/execute` (2-year, `CH`, `confirmed=true`) -> `200 OK` (`SYNTH-20261204085924-fa6048`)
  4. `POST /api/v1/data-feeding/batches/{batch_id}/rollback` -> `200 OK` (`ROLLED_BACK`, `deleted: 124`)
  5. `POST /api/v1/data-feeding/execute` (5-year, `BOTH`, `confirmed=true`) -> `200 OK` (`SYNTH-20261204085924-b02225`: `employees: 8, crm: 240, projects: 30, finance: 120, support: 120`)
