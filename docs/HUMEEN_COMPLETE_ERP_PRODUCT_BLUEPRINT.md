# HUMEEN OS — Complete ERP Product Blueprint

## Priority Classification
- **P0 (Essential Foundations)**: Company/Branch isolation (Chennai & Coimbatore), RBAC (`Sidebar.tsx`, `MobileNav.tsx`, FastAPI `require_roles`), Client Portal isolation (`/portal`), Double-Entry Accounting & Trial Balance (`finance.py`), Audit Trail (`AuditLog`), Company Announcements & Private Channels (`communication.py`).
- **P1 (Core Business Operations)**: 15-Stage CRM Pipeline + 100-pt Scoring + Duplicate Detection (`crm.py`), 14-Stage ATS + Employee 360° + Payslip PDF (`hrms.py`, `employees.py`), Project WBS + Gantt + Profitability (`projects.py`), Procurement P2P (`procurement.py`), Inventory/POS/Assets (`inventory.py`, `finance.py`).
- **P2 (Conditional/Extensible)**: Recruitment Email IMAP/SMTP auto-fetch (`NOT_CONFIGURED` until credentials are provided), Multi-instance Redis WebSocket fan-out, Vendor Portal.
- **EXCLUDED**: Manufacturing/MRP, E-commerce storefront, separate physical DBs per module.
