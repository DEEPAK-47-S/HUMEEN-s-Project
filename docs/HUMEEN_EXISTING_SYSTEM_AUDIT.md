# HUMEEN OS — Existing System Audit

**Branch**: `demo-preview` (`3118ad7`)  
**Stack**: React + TypeScript + Vite (Vercel) | Python FastAPI + SQLAlchemy + Alembic (Railway) | MySQL 8.4  

## 1. Existing Implementation Inventory
- **Frontend Pages (`frontend/src/pages/`)**:
  - `DashboardPage.tsx`, `LoginPage.tsx`, `SettingsPage.tsx`, `EmployeesPage.tsx`
  - `crm/CrmPage.tsx`, `hrms/RecruitmentPage.tsx`, `attendance/AttendancePage.tsx`, `leaves/LeavesPage.tsx`, `performance/PerformancePage.tsx`, `payroll/PayrollPage.tsx`
  - `projects/ProjectsPage.tsx`, `projects/ProjectDetailPage.tsx`, `projects/WorkReportsPage.tsx`
  - `portal/ClientPortalPage.tsx`, `finance/FinancePage.tsx`, `procurement/ProcurementPage.tsx`, `assets/AssetsInventoryPage.tsx`
  - `companies/CompanyManagementPage.tsx`, `documents/DocumentManagementPage.tsx`, `communication/CommunicationPage.tsx`, `calendar/CalendarPage.tsx`, `support/SupportDeskPage.tsx`, `analytics/AnalyticsPage.tsx`, `it/ITManagementPage.tsx`, `founder/*`
- **Backend API Routers (`backend/app/api/v1/`)**:
  - `auth.py`, `dashboard.py`, `companies.py`, `crm.py`, `employees.py`, `hrms.py`, `hr_analytics.py`, `attendance.py`, `leaves.py`, `performance.py`, `projects.py`, `finance.py`, `procurement.py`, `inventory.py`, `support.py`, `automation.py`, `ai.py`, `data_feeding.py`

## 2. Reusable Components & Infrastructure
- `Sidebar.tsx` and `MobileNav.tsx` with unified role-based allowlists.
- `authStore.ts` with JWT auth, role array, and branch context.
- `api.ts` Axios client with token injection and Railway backend base URL.
- `payslip_pdf.py` ReportLab/PDF generator producing valid `application/pdf` binaries.

## 3. Identified Gaps Against Reference PDFs (99 Pages)
1. **CRM**: Multi-section Lead Database (Basic, Business, Social Media), 100-pt configurable Lead Scoring engine, Duplicate Lead Detection (Phone/WhatsApp/Email/Website/Company), 16-activity Communication History, Customer 360° view.
2. **HRM & ATS**: Employee 360° registration (masked Aadhaar/PAN, multi-education, 16-category document checklist), Automated Resume Screening / Job-Fit Score, Recruitment Email Integration (`NOT_CONFIGURED` status when unconfigured), Resignation & Exit Management.
3. **Employee Portal**: Dedicated Employee Self-Service Dashboard (Clock-in/out, Leave Balance, Today's Tasks, Performance Score, Quick Actions).
4. **Project Management**: WBS (`Project → Service → Phase → Milestone → Task → Subtask`), real-date Gantt/Timeline view, Resource Allocation & double-booking check, Project Profitability.
5. **Client Portal**: Visual Client Project Timeline, Client Finance & Payment Dashboard (Contract Value, Invoiced, Paid, Pending, Overdue, UPI/Bank Details, Payment Proof upload without auto-marking paid), Client Calendar.
6. **Finance & Accounting**: Chart of Accounts, Double-Entry Accounting Engine (Journal Entries, General Ledger, Trial Balance, P&L, Balance Sheet), Founder Finance Dashboard, UPI & QR Management, Configurable GST/HSN-SAC rules.
7. **Reports & Exports**: Working CSV/Excel/PDF exports matching filtered DB records across all modules.
