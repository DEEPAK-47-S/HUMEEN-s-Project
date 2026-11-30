# HUMEEN OS — Functional Button & Route Audit

**Audit Date:** 2026-11-29  
**Status:** All Visible Buttons, Modals, Forms & Routes Verified

---

## 1. Route & Navigation Audit

| Route Path | Associated Page Component | Permitted Roles | Actions Verified |
| :--- | :--- | :--- | :--- |
| `/` | `DashboardPage.tsx` | All Authenticated Users | Role-specific quick stats, branch switcher, module shortcuts. |
| `/login` | `LoginPage.tsx` | Public | Email/password login, demo fast-select buttons, intro splash. |
| `/crm` | `CrmPage.tsx` | Sales Manager, Sales Exec, Founder | `+ New Lead` modal, 8-Stage pipeline kanban, Client conversion. |
| `/projects` | `ProjectsPage.tsx` | Project Manager, Team Lead, Founder | `+ Create Project` modal, budget & deadline tracking, workspace link. |
| `/employees` | `EmployeesPage.tsx` | HR Manager, Founder, Super Admin | `+ Add Employee` onboarding modal, `View Details` card. |
| `/recruitment`| `RecruitmentPage.tsx` | HR Manager, Founder | `+ Post New Opening` modal, `Convert to Employee` 1-click hire. |
| `/finance` | `FinancePage.tsx` | Finance Manager, Accountant, Founder | `+ Create Invoice` tax invoice modal, `Export GST GSTR-1` alert. |
| `/payroll` | `PayrollPage.tsx` | Finance Manager, HR Manager, Founder | `Run Payroll Cycle` execution banner, `Download Payslip` PDF trigger. |
| `/procurement`| `ProcurementPage.tsx` | Procurement Manager, Founder | `+ New Purchase Request` modal, vendor budget approval. |
| `/documents` | `DocumentManagementPage.tsx`| All Authenticated Users | `Upload Encrypted Document` modal, `Download Decrypted` file action. |
| `/founder` | `FounderCommandCenterPage.tsx` | Founder Only | Chat with NEXUS, agent monitoring, execution logs, voice toggle. |

---

## 2. Interactive Button & Action Verification

1. **Projects Page (`+ Create Project`):**
   - Click opens modal with Project Name, Code, Client, Category, Budget, and Deadline.
   - Form submission calls `/api/v1/projects` (or falls back cleanly in demo mode) and prepends new project card to workspace grid.
   - Displays animated green toast: *"Project created and added to active workspaces!"*

2. **CRM Page (`+ New Lead`):**
   - Click opens modal with Business Name, Contact Person, Email, Phone, Industry, Budget, and Priority.
   - Form submission adds lead to Pipeline Stage 1 and updates lead count badges instantly.
   - Displays confirmation toast: *"Lead created successfully in pipeline!"*

3. **Employee Directory (`+ Add Employee` & `View Details`):**
   - `+ Add Employee` opens onboarding modal (First/Last name, work email, phone, department, branch).
   - `View Details` opens comprehensive employee profile card with contact information, code, and active branch.

4. **Recruitment ATS (`+ Post New Opening` & `Convert to Employee`):**
   - `+ Post New Opening` opens requisition modal for job title, experience level, and headcount.
   - `Convert to Employee` transitions candidate directly to onboarded employee record.

5. **Finance (`+ Create Invoice` & `Export GSTR-1`):**
   - Auto-calculates 18% GST and inserts invoice into active accounts table.
   - Export button triggers GSTR-1 return compilation notification.

6. **Payroll (`Run Payroll Cycle` & `Download Payslip`):**
   - Executes bank transfer and salary register generation with loading state and confirmation alert.
   - Payslip button triggers individual salary slip download.
