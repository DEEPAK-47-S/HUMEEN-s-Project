# HUMEEN OS — Security & Database Integrity Report

## Security & RBAC
- Enforced `require_roles` and `get_branch_scope` on CRM, HRM, Payroll, Finance, and Project endpoints.
- Masked Aadhaar, PAN, and bank account numbers for non-privileged callers in `hrms.py` and `finance.py`.
- Enforced maker-checker payment verification (`recorded_by != current_user.email`) and unpublished-payslip `403` gate.
- Client Portal overview (`GET /projects/client-portal/overview-v2`) scopes strictly to authenticated `Client.id` and `client_visible` records.

## Database & Migrations
- Preserved FastAPI + SQLAlchemy + MySQL 8.4 + Alembic architecture.
- Added idempotent Alembic migrations `m9a0b1c2d3e4_add_salary_structures_table.py` and `n0a1b2c3d4e5_add_lead_code_and_profile_details.py`.
