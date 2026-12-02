# HUMEEN OS — Reference Requirement Traceability Matrix

**Sources:**
- **Reference A:** `HUMEEN ERP – ADVANCED CRM MODULE.pdf` (71 pages: CRM pp. 1–15, HRM & ATS pp. 16–39, Finance/Accounting/Banking/Procurement/POS/Inventory/Assets pp. 40–71)
- **Reference B:** `humeen erp employee portal , project manager portal , client portal dashboard .pdf` (28 pages, 41 numbered sections)
- **Reference C:** Payslip Screenshot (`media_1796189148641_4bcfc62d.jpg`)

**Architecture:** React + TypeScript + Vite (Vercel) | Python + FastAPI + SQLAlchemy + Alembic (Railway) | MySQL 8.4 ONLY

---

## 1. Reference A — Advanced CRM (Pages 1–15)

| Req ID | Source | Section / Requirement | Existing Module / Model / Page | Classification | Required Changes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| CRM-01 | Ref A p.1–2 | Sec 2: CRM Dashboard (25 KPIs + filters + drill-down) | `crm.py`, `frontend/src/pages/crm/` | `IMPLEMENTED BUT INCOMPLETE` | Add missing KPIs (Unqualified, Pending Qualification, Hot/Warm/Cold, Follow-ups Due/Overdue, Industry/Service stats) |
| CRM-02 | Ref A p.2–3 | Sec 3A–C: Lead Information Database (Personal, Social, Business) | `Lead` in `backend/app/models/crm.py` | `IMPLEMENTED BUT INCOMPLETE` | Add `lead_contacts`, `lead_social_profiles`, `lead_business_details` or extended fields + multi-step form |
| CRM-03 | Ref A p.3–4 | Sec 4: Lead Source Tracking (19 sources, UTM, immutable Original Source) | `Lead.source` | `IMPLEMENTED BUT INCOMPLETE` | Add `original_source` (immutable), `latest_source`, UTM fields |
| CRM-04 | Ref A p.4–5 | Sec 5: Automatic Lead Qualification & 100-pt Scoring | `Lead` | `MISSING` | Add configurable 100-pt scoring, Hot/Warm/Cold temperature, manual override with reason & history |
| CRM-05 | Ref A p.5–6 | Sec 6: Lead Communication History (16 activity types, chronological) | `LeadActivity` | `IMPLEMENTED BUT INCOMPLETE` | Ensure append-only timeline with all 16 activity types & attachments |
| CRM-06 | Ref A p.6–7 | Sec 7: Meeting Management (modes, statuses, outcomes, calendar link) | `Calendar` / `CRM` | `MISSING` | Add `lead_meetings` table + endpoints + calendar sync |
| CRM-07 | Ref A p.7–8 | Sec 8: Follow-up Management & Reminders | `CRM` | `IMPLEMENTED BUT INCOMPLETE` | Add `lead_followups` with statuses (Pending/Due Today/Completed/Overdue/Rescheduled/Cancelled) |
| CRM-08 | Ref A p.8 | Sec 9: 15-Stage Sales Pipeline Kanban + Stage History | `CRM` | `IMPLEMENTED BUT INCOMPLETE` | Expand to all 15 stages + `lead_status_history` tracking entry/exit/time-spent |
| CRM-09 | Ref A p.8–9 | Sec 10: Lost Lead Management (never delete, 13 reasons, re-approach) | `CRM` | `IMPLEMENTED BUT INCOMPLETE` | Add Lost modal with reason, competitor, deal value, re-approach date |
| CRM-10 | Ref A p.9–10 | Sec 11: Future Targeting & Lead Nurturing | `CRM` | `MISSING` | Add Future Opportunities section + configurable targeting reminders |
| CRM-11 | Ref A p.10 | Sec 12: Proposal & Quotation Management | `CRM` | `IMPLEMENTED BUT INCOMPLETE` | Add `lead_proposals` with revisions, PDF, statuses |
| CRM-12 | Ref A p.10–11 | Sec 13: Customer Conversion & Customer 360° | `Customer` / `Client` | `IMPLEMENTED BUT INCOMPLETE` | Prevent duplicate customers on conversion; build unified Customer 360° view |
| CRM-13 | Ref A p.11–12 | Sec 14: Customer Segmentation & Saved Segments | `CRM` | `MISSING` | Add advanced segment filters + saved `crm_segments` |
| CRM-14 | Ref A p.12 | Sec 15: Lead Document & Attachment Management | `documents` | `IMPLEMENTED BUT INCOMPLETE` | Link attachments to lead activities & categories |
| CRM-15 | Ref A p.12–13 | Sec 16–17: Duplicate Lead Detection & Automation Rules | `CRM` | `MISSING` | Normalize phone/WhatsApp/email/website/company for duplicate check |
| CRM-16 | Ref A p.13 | Sec 18: 13 CRM Reports + CSV/Excel Export | `analytics` / `crm` | `IMPLEMENTED BUT INCOMPLETE` | Add all 13 reports with weekly/monthly/quarterly/yearly filters & CSV/Excel export |

---

## 2. Reference A — Advanced HRM & ATS (Pages 16–39)

| Req ID | Source | Section / Requirement | Existing Module / Model / Page | Classification | Required Changes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| HRM-01 | Ref A p.16–17 | Sec 2: HRM Dashboard (25 metrics + filters) | `hrms.py`, `frontend/src/pages/hrms/` | `IMPLEMENTED BUT INCOMPLETE` | Wire all 25 real-time metrics from MySQL |
| HRM-02 | Ref A p.17–19 | Sec 3A–D: Employee Registration Wizard (Personal, Identity, Education, Employment) | `employee.py`, `EmployeesPage.tsx` | `IMPLEMENTED BUT INCOMPLETE` | Add multi-step wizard, masked Aadhaar/PAN, multiple education records |
| HRM-03 | Ref A p.19–20 | Sec 4: Bank Account & Salary Structure (encrypted/masked) | `employee.py`, `payroll` | `IMPLEMENTED BUT INCOMPLETE` | Add per-employee configurable salary structure + masked bank details |
| HRM-04 | Ref A p.20–21 | Sec 5: Employee Document Vault (16 categories, checklist) | `documents` | `IMPLEMENTED BUT INCOMPLETE` | Add Missing/Uploaded/Verified/Rejected checklist & real download |
| HRM-05 | Ref A p.21–22 | Sec 6: Employee Directory & Employee 360° | `EmployeesPage.tsx` | `IMPLEMENTED BUT INCOMPLETE` | Add Employee 360° drawer/page unifying all HR/work/payroll/asset data |
| HRM-06 | Ref A p.22–26 | Sec 7A–F: Complete ATS (Jobs, Email Adapter, Resume Screening, 14-stage Kanban, Interviews, Offers, Conversion) | `hrms.py` | `IMPLEMENTED BUT INCOMPLETE` | Add resume text extraction, job-fit match, 14-stage Kanban, interview scorecard, offer-to-employee conversion |
| HRM-07 | Ref A p.26–27 | Sec 8: Attendance & Clock Register (Clock In/Out, Break Start/End, Corrections) | `attendance.py`, `frontend/src/pages/attendance/` | `IMPLEMENTED BUT INCOMPLETE` | Add Break Start/End, correction approval audit trail, downloadable register |
| HRM-08 | Ref A p.27–28 | Sec 9: Leave Management (9 types, overlap check, payroll sync) | `leave.py`, `frontend/src/pages/leaves/` | `ALREADY IMPLEMENTED AND VERIFIED` | Verify overlap prevention & unpaid leave payroll sync |
| HRM-09 | Ref A p.28–31 | Sec 10–11: Performance (100-pt weighted) & Appraisals | `performance.py`, `frontend/src/pages/performance/` | `IMPLEMENTED BUT INCOMPLETE` | Separate auto-calculated ERP metrics from manager qualitative feedback + appraisal history |
| HRM-10 | Ref A p.31–33 | Sec 12: Payroll & Salary Management | `frontend/src/pages/payroll/` | `IMPLEMENTED BUT INCOMPLETE` | Effective-dated statutory rules, approval workflow, real PDF payslip |
| HRM-11 | Ref A p.34–36 | Sec 13–16: Productivity, Onboarding, Exit Management, Notifications | `hrms.py` | `IMPLEMENTED BUT INCOMPLETE` | Add onboarding checklist, exit settlement workflow, HR notifications |
| HRM-12 | Ref A p.36 | Sec 17: 20 HR Reports (PDF/Excel/CSV) | `hrms` / `analytics` | `MISSING` | Add exportable HR reports |

---

## 3. Reference A — Finance, Accounting, Procurement, POS, Assets, Inventory (Pages 40–71)

| Req ID | Source | Section / Requirement | Existing Module / Model / Page | Classification | Required Changes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| FIN-01 | Ref A p.40–41 | Sec 2: Finance Dashboard (26 metrics + filters) | `finance.py`, `frontend/src/pages/finance/` | `IMPLEMENTED BUT INCOMPLETE` | Distinguish invoiced revenue vs cash received; add branch/dept breakdowns |
| FIN-02 | Ref A p.41–44 | Sec 3–4: Branch Finance, Bank/Payment Accounts, Founder Personal Account Treatment, Account Ledger | `finance.py` | `IMPLEMENTED BUT INCOMPLETE` | Add 10 account types, masked account numbers, founder-funded expense classification, per-account ledger |
| FIN-03 | Ref A p.44–46 | Sec 5–6: UPI/QR, Payment Proof, Bank Reconciliation (PDF/CSV/Excel) | `finance.py` | `MISSING` | Add UPI/QR registry, proof upload (draft only), bank statement reconciliation |
| FIN-04 | Ref A p.46–50 | Sec 7–9: Income, Expenses (5 categories), OCR Bill Drafts | `finance.py` | `IMPLEMENTED BUT INCOMPLETE` | Add duplicate bill detection & OCR draft extraction |
| FIN-05 | Ref A p.50–51 | Sec 10: Founder Capital, Loans, Withdrawals, Reimbursements | `founder` | `IMPLEMENTED BUT INCOMPLETE` | Separate equity, loan, salary, reimbursement, drawings |
| FIN-06 | Ref A p.52–54 | Sec 11–13: CRM-to-Invoice, A4 Invoice PDF, Accounts Receivable | `finance.py` | `IMPLEMENTED BUT INCOMPLETE` | Add genuine A4 Invoice PDF generation + partial/multi-payment allocation |
| FIN-07 | Ref A p.54–55 | Sec 14: Configurable GST & Tax Management | `finance.py` | `IMPLEMENTED BUT INCOMPLETE` | Configurable HSN/SAC tax rates, CGST/SGST/IGST, Sales/Purchase/ITC registers |
| FIN-08 | Ref A p.55–57 | Sec 15–16: Vendors, Procurement & Purchase Orders | `procurement.py`, `ProcurementPage.tsx` | `ALREADY IMPLEMENTED AND VERIFIED` | Verify PR -> PO -> GRN -> Vendor Invoice -> Payment flow |
| FIN-09 | Ref A p.57–58 | Sec 17: POS & Sales Management | `finance` / `inventory` | `MISSING` | Add POS entry, return, refund, daily closing |
| FIN-10 | Ref A p.58–60 | Sec 18–19: Asset Management & Inventory Stock Movement | `assets`, `procurement` | `IMPLEMENTED BUT INCOMPLETE` | Add asset transfer/depreciation & stock movement ledger |
| FIN-11 | Ref A p.60–65 | Sec 20–24: Client Financial Visibility, Legal Docs, Payroll Accounting, Approvals, 30 Financial Reports | `portal`, `documents`, `finance` | `IMPLEMENTED BUT INCOMPLETE` | Add approval limits, prevent self-approval, 30 exportable reports |
| FIN-12 | Ref A p.65–66 | Sec 25–26: Double-Entry Accounting Engine & Financial Automation | `finance.py` | `MISSING` | Add `chart_of_accounts`, `journal_entries`, `journal_entry_lines` with balanced debit/credit validation |

---

## 4. Reference B — Employee, Project Manager & Client Portals (Pages 1–28, Sections 1–41)

| Req ID | Source | Section / Requirement | Existing Module / Model / Page | Classification | Required Changes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| PRT-01 | Ref B Sec 1–12 | Employee Self-Service Portal (Login, Dashboard, Profile, Attendance/Breaks, My Tasks, Work Proof, Calendar, Dept Workspace, Performance, Leave, Payroll/Payslip, Notifications) | `portal`, `attendance`, `leaves`, `payroll`, `calendar` | `IMPLEMENTED BUT INCOMPLETE` | Unify Employee Portal dashboard, Break Start/End, Work Proof upload, real PDF payslip |
| PRT-02 | Ref B Sec 13–25 | Project Manager Portal (Dashboard, Creation, Client-Service structure, WBS `Project->Service->Phase->Milestone->Task->Subtask`, Dependencies, Calendar sync, Progress weights, Kanban/Gantt/List, Docs, Comms, Multi-level Approvals, Profitability, Resource Allocation) | `projects.py`, `frontend/src/pages/projects/` | `IMPLEMENTED BUT INCOMPLETE` | Add WBS hierarchy, task dependencies, weighted progress, multi-level approval workflow, resource capacity view |
| PRT-03 | Ref B Sec 26–35 | Client Self-Service Portal (Login, Dashboard, Project/Service View, Timeline, Deliverables, Approvals/Revisions, Finance/Invoices/Receipts, Calendar, Communication, Notifications) | `portal`, `frontend/src/pages/portal/` | `IMPLEMENTED BUT INCOMPLETE` | Strict `client_id` ownership enforcement, client-visible milestone timeline, deliverable approval/revision, invoice PDF download |
| PRT-04 | Ref B Sec 36–41 | Centralized Workflow, Automatic Notification Engine, RBAC, Shared MySQL Integration | `workflow.py`, `support.py`, `identity.py` | `IMPLEMENTED BUT INCOMPLETE` | Event-driven deduplicated notification engine + calendar/progress/approval sync |

---

## 5. Reference C — Exact Payslip PDF Visual Spec (`media_1796189148641_4bcfc62d.jpg`)

| Req ID | Visual Element | Current State | Classification | Required Changes |
| :--- | :--- | :--- | :--- | :--- |
| PAY-01 | Genuine `.pdf` binary (`application/pdf`, `%PDF-` header, `Payslip_<ID>_<YYYY-MM>.pdf`) | Downloads `.html` file | `BROKEN` | Replace HTML download with ReportLab PDF generator |
| PAY-02 | Header: Humeen blue square logo + Company Name & verified address (left), `Payslip For the Month` + Month Year (right), divider | HTML placeholder | `MISSING` | Render exact header in ReportLab |
| PAY-03 | Employee Summary (left): Employee Name, Employee ID, Pay Period, Pay Date | HTML placeholder | `MISSING` | Render exact left summary block |
| PAY-04 | Net Pay Summary Card (right): rounded border, pale green upper box, green vertical accent bar, bold `₹X,XXX.00`, `Total Net Pay`, dotted divider, `Paid Days`, `LOP Days` | HTML placeholder | `MISSING` | Render exact green-accented card |
| PAY-05 | Two-column Earnings & Deductions rounded table with `Gross Earnings` & `Total Deductions` subtotals | HTML placeholder | `MISSING` | Render balanced 2-column table |
| PAY-06 | Full-width `TOTAL NET PAYABLE` (`Gross Earnings - Total Deductions`) band with pale green value box | HTML placeholder | `MISSING` | Render exact bottom band |
| PAY-07 | Right-aligned `Amount In Words : Indian Rupee ... Only` + centered `-- This is a system-generated document. --` footer | HTML placeholder | `MISSING` | Implement Indian numbering words converter + footer |
