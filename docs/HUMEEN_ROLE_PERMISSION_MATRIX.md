# HUMEEN OS — Role & Permission Matrix

**Version:** 1.0  
**Date:** 2026-11-29  
**Enforcement Path:** Server-side dependency `require_roles(...)` and database row-level scopes (`company_id`, `branch_id`).

---

## 1. Supported User Roles

1. **Founder / Super Admin:** Global business authority; full access to all legal entities, branches, financial ledgers, and AI Command Center.
2. **System Administrator:** Technical user, session management, branch provisioning, and audit logs. *(Restricted: Cannot view salary or full financial ledgers without explicit finance roles).*
3. **HR Manager:** Staff onboarding, employee directory, leave approval, ATS candidate pipeline, and attendance corrections.
4. **Finance Manager / Accountant:** Invoices, journal entries, accounts receivable, payables, tax rates, and payroll cycle review.
5. **Sales Manager / Sales Executive:** Leads, pipeline stages, client conversion, deal values, and CRM activity logs.
6. **Project Manager:** Project creation, task assignment, milestones, Gantt timelines, budget tracking, and work report review.
7. **Department Manager / Team Leader:** Team task allocation, daily work report review, attendance monitoring, and leave recommendations.
8. **Employee:** Self-service profile, own attendance check-in/out, leave requests, assigned tasks, daily work report submission, and personal payslips.
9. **Client / Client Admin:** Dedicated external portal; views only their company's projects, milestones, invoices, and support tickets.
10. **Procurement / Inventory Manager:** Vendor comparison, purchase orders, goods receipts, and asset allocation registers.
11. **Support Desk Executive:** Ticket queue, SLA monitoring, customer communication, and ticket escalation.

---

## 2. Granular Permissions & Role Mapping Matrix

| Permission Key | Description | Founder / Admin | HR Manager | Finance Mgr | Sales Mgr | Project Mgr | Employee | Client |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `company.manage` | Manage company legal entities & branches | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `ai.founder_access` | Access Founder AI Command Center & Realtime Voice | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `ai.approval.execute`| Execute approved Level B financial/HR mutations | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `crm.lead.create` | Create and qualify new sales leads | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| `crm.lead.convert` | Convert won lead to formal Client entity | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| `project.create` | Create workspaces, projects, and budgets | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| `project.task.assign`| Create and assign tasks to staff members | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| `project.work_report`| Submit daily work reports | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ |
| `hr.employee.onboard`| Onboard new employees & assign branches | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `hr.leave.approve` | Approve or reject employee leave applications | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `payroll.run` | Initiate payroll cycle & calculate deductions | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `finance.invoice.create`| Create new GST-compliant tax invoice | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `finance.gstr1.export`| Export GST GSTR-1 returns | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `procurement.po.create`| Issue purchase order to vendor | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `document.download` | Download decrypted files from secure vault | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ (Own) | ✅ (Shared) |

---

## 3. Row-Level Data Scoping Invariants

1. **Company Isolation:** Users can never query records outside their assigned `company_id`.
2. **Branch Isolation:** Non-founder staff are bounded by their assigned `branch_id` (e.g. Chennai HQ vs Coimbatore). A Branch Manager cannot approve leave or assign tasks for another branch.
3. **Employee Self-Service Isolation:** An employee can view only their own attendance, leave balances, assigned tasks, and payslips. Accessing another employee's records yields `403 Forbidden`.
4. **Client Portal Isolation:** Client users are strictly bounded to `client_id == active_user.client_id`. Internal notes, employee salaries, and other client profiles are excluded from API queries at the database level.
