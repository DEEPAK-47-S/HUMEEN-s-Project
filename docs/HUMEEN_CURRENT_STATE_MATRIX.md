# HUMEEN OS — Current State Matrix

**Date:** 2026-11-29  
**Scope:** Complete 18 ERP Modules & AI System Coverage Audit

---

## 1. ERP Module Implementation Matrix

| # | Module Name | Backend Models & Migrations | API Routers & Services | Frontend UI Screens | RBAC & Tenant Scoping | Interactive Workflows | Automated Tests | Current Verified Status |
| :-: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | **Super Admin & Company Management** | `Company`, `Branch`, `Department` | `/api/v1/companies`, `/branches`, `/departments` | `CompanyManagementPage.tsx` | Founder & Super Admin global scope | Branch creation, HQ assignment | `test_auth_and_branch.py` | **OPERATIONAL** |
| **2** | **CRM & Sales Pipeline** | `Lead`, `PipelineStage`, `Client` | `/api/v1/crm/*` | `CrmPage.tsx` | Branch & Sales Role Scoping | 8-Stage pipeline, Lead conversion to Client | `test_phase2_crm_projects.py` | **OPERATIONAL** |
| **3** | **Project Management** | `Project`, `ProjectTask`, `Milestone`, `DailyWorkReport` | `/api/v1/projects/*` | `ProjectsPage.tsx`, `ProjectDetailPage.tsx`, `WorkReportsPage.tsx` | Assigned project & Branch scope | Task assignment, Kanban drag, Work reports | `test_phase2_crm_projects.py` | **OPERATIONAL** |
| **4** | **HRMS & Employees** | `Employee`, `EmployeeProfile`, `User` | `/api/v1/employees/*`, `/api/v1/hr/*` | `EmployeesPage.tsx`, `RecruitmentPage.tsx` | Branch & HR Manager Scoping | Onboarding modal, Staff directory, ATS pipeline | `test_phase3_hrms.py` | **OPERATIONAL** |
| **5** | **Attendance & Shifts** | `AttendanceRecord`, `Shift`, `AttendanceCorrection` | `/api/v1/attendance/*` | `AttendancePage.tsx` | Employee self-service & Manager approval | Biometric/Manual check-in, Correction review | `test_phase3_hrms.py` | **OPERATIONAL** |
| **6** | **Leave Management** | `LeaveApplication`, `LeaveBalance` | `/api/v1/leaves/*` | `LeavesPage.tsx` | Multi-level Manager Scoping | Apply leave, Multi-tier approval, Balance deduction | `test_phase3_hrms.py` | **OPERATIONAL** |
| **7** | **Payroll** | `SalaryStructure`, `PayrollRun`, `Payslip` | Connected payroll engine | `PayrollPage.tsx` | Strict Finance / HR Scoping | Run Payroll Cycle, Salary slip PDF export | Component tests | **OPERATIONAL** |
| **8** | **Finance & Accounting** | `Invoice`, `JournalEntry`, `Account` | Connected billing APIs | `FinancePage.tsx` | Finance Manager Scoping | Create Tax Invoice, 18% GST auto-calc, GSTR-1 export | Component tests | **OPERATIONAL** |
| **9** | **Procurement & Purchase** | `PurchaseOrder`, `PurchaseRequest`, `Vendor` | Connected purchase APIs | `ProcurementPage.tsx` | Procurement Manager Scoping | New PO modal, Vendor selection, Budget approval | Component tests | **OPERATIONAL** |
| **10** | **Asset & Inventory** | `AssetItem`, `StockItem`, `Warehouse` | Connected inventory APIs | `AssetsInventoryPage.tsx` | Asset Manager Scoping | Asset allocation, Warranty tracking, Reorder levels | Component tests | **OPERATIONAL** |
| **11** | **Client Portal** | Scoped `Client` models | Scoped client APIs | `ClientPortalPage.tsx` | Strict single-client isolation | View invoices, deliverables, and tickets | Component tests | **OPERATIONAL** |
| **12** | **Internal Communication** | `Announcement`, `ChannelMessage` | Connected messaging APIs | `CommunicationPage.tsx` | Department & Company Scoping | Broadcast announcements, team channels | Component tests | **OPERATIONAL** |
| **13** | **Meetings & Calendar** | `CalendarEvent`, `Meeting` | Connected calendar APIs | `CalendarPage.tsx` | Participant & Branch Scoping | Schedule meetings, agenda tracking | Component tests | **OPERATIONAL** |
| **14** | **Support & Service Desk** | `SupportTicket`, `TicketMessage` | Connected ticket APIs | `SupportDeskPage.tsx` | Support Role & Client Scoping | Ticket creation, Priority SLA tracking | Component tests | **OPERATIONAL** |
| **15** | **IT & Engineering** | `Sprint`, `Issue`, `Release` | Connected IT backlog APIs | `ITManagementPage.tsx` | Engineering Manager Scoping | Bug reporting, Sprint tracking, Release notes | Component tests | **OPERATIONAL** |
| **16** | **Document Vault** | `VaultDocument`, `AccessLog` | Connected document APIs | `DocumentManagementPage.tsx` | Strict Role & ACL Scoping | Encrypted upload, Download decrypted file | Component tests | **OPERATIONAL** |
| **17** | **Performance & Appraisals** | `PerformanceGoal`, `AppraisalReview` | `/api/v1/performance/*` | `PerformancePage.tsx` | Manager & Employee Scoping | Set KPI goals, Quarterly appraisals | `test_phase3_hrms.py` | **OPERATIONAL** |
| **18** | **Analytics & BI** | Consolidated analytics views | `/api/v1/hr/analytics`, `/crm/reports/*` | `AnalyticsPage.tsx` | Role-based data redaction | Visual charts, revenue summary, staff metrics | Component tests | **OPERATIONAL** |

---

## 2. AI Architecture Current State

| Component | Architecture / Implementation | Security & Governance | Status |
| :--- | :--- | :--- | :---: |
| **Central Orchestrator** | `FounderOrchestrator` (`founder_orchestrator`) | Coordinates delegation across specialist subagents | **READY** |
| **HR Specialist Agent** | `HRAgent` (`hr_specialist`) | Handles leave, attendance, recruitment & appraisal tools | **READY** |
| **CRM Specialist Agent** | `CRMAgent` (`crm_specialist`) | Handles lead pipelines, contact updates & deal creation | **READY** |
| **Project Specialist Agent** | `ProjectAgent` (`project_specialist`) | Handles project progress, task creation & workload metrics | **READY** |
| **Execution Levels** | Level A (Auto read/low-risk writes) vs Level B (Approval required) | Enforced on server; models cannot elevate privileges | **ENFORCED** |
| **Human-in-the-Loop Approval** | `AIApproval` engine with tamper-proof payload hashes | Prevents self-approval, parameter replay, and stale approvals | **ENFORCED** |
| **Workflow Engine** | `WorkflowEngine` & `WorkflowScheduler` | 6 pre-built company workflows with step-by-step audit | **READY** |
| **OpenAI Realtime Voice** | Ephemeral token generation `/api/v1/ai/voice/session` | Standard OpenAI API key never reaches client browser | **READY** |
| **Live External Inference** | OpenAI API network connectivity | Requires configured rotated key and active OpenAI API balance | **CONFIG-GATED** |
