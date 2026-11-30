# HUMEEN OS — AI Tool Catalog

**Version:** 1.0  
**Date:** 2026-11-29  
**Execution Levels:**
- **Level A:** Low-risk query or safe operational write. Executes automatically within active transaction.
- **Level B:** High-impact business state modification. Queues for mandatory human approval.
- **Level C:** Prohibited (Arbitrary SQL, OS commands, privilege elevation). Blocked automatically.

---

## 1. HR Specialist Tools (`hr_specialist`)

| Tool Name | Type | Level | Required Roles | Purpose / Description |
| :--- | :---: | :---: | :--- | :--- |
| `get_employee_summary` | Read | **Level A** | `Founder`, `Super Admin`, `HR Manager`, `Branch Manager` | Retrieves employee count by department and branch. |
| `get_attendance_records` | Read | **Level A** | `Founder`, `Super Admin`, `HR Manager`, `Branch Manager` | Retrieves daily attendance status and exceptions. |
| `get_leave_balances` | Read | **Level A** | `Founder`, `Super Admin`, `HR Manager`, `Branch Manager` | Checks leave balance and active entitlements. |
| `get_recruitment_pipeline` | Read | **Level A** | `Founder`, `Super Admin`, `HR Manager`, `Branch Manager` | Summarizes open job requisitions and candidate stages. |
| `get_performance_summary` | Read | **Level A** | `Founder`, `Super Admin`, `HR Manager`, `Branch Manager` | Returns appraisal ratings and milestone reviews. |
| `apply_leave` | Write | **Level A** | `Founder`, `Super Admin`, `HR Manager`, `Branch Manager` | Submits a leave request on behalf of an employee. |
| `approve_leave_application` | Write | **Level B** | `Founder`, `Super Admin`, `HR Manager` | Approves pending leave; queues for human authorization. |
| `update_employee_record` | Write | **Level B** | `Founder`, `Super Admin`, `HR Manager` | Updates critical staff records; requires approval. |

---

## 2. CRM Specialist Tools (`crm_specialist`)

| Tool Name | Type | Level | Required Roles | Purpose / Description |
| :--- | :---: | :---: | :--- | :--- |
| `get_leads` | Read | **Level A** | `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive` | Lists active leads within assigned branch scope. |
| `search_leads` | Read | **Level A** | `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive` | Searches leads by business name or contact email. |
| `get_pipeline_summary` | Read | **Level A** | `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive` | Summarizes 8-stage sales pipeline metrics. |
| `get_deal_summary` | Read | **Level A** | `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive` | Aggregates deal values and expected closing dates. |
| `create_lead` | Write | **Level A** | `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive` | Creates a new prospective lead in pipeline stage 1. |
| `move_lead_stage` | Write | **Level A** | `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive` | Transitions lead between pipeline stages. |
| `create_deal` | Write | **Level B** | `Founder`, `Super Admin`, `Sales Manager` | Finalizes high-value deal; requires Founder approval. |

---

## 3. Project Specialist Tools (`project_specialist`)

| Tool Name | Type | Level | Required Roles | Purpose / Description |
| :--- | :---: | :---: | :--- | :--- |
| `get_projects` | Read | **Level A** | `Founder`, `Super Admin`, `Project Manager`, `Team Lead` | Lists active workspaces and project status. |
| `get_project_progress` | Read | **Level A** | `Founder`, `Super Admin`, `Project Manager`, `Team Lead` | Calculates completion percentage and milestone health. |
| `get_overdue_tasks` | Read | **Level A** | `Founder`, `Super Admin`, `Project Manager`, `Team Lead` | Identifies tasks past deadline requiring manager follow-up. |
| `get_team_workload` | Read | **Level A** | `Founder`, `Super Admin`, `Project Manager`, `Team Lead` | Returns active task load per engineer. |
| `create_task` | Write | **Level A** | `Founder`, `Super Admin`, `Project Manager`, `Team Lead` | Adds a task with priority, assignee, and deadline. |
| `update_task` | Write | **Level A** | `Founder`, `Super Admin`, `Project Manager`, `Team Lead` | Updates task status (Backlog $\to$ In Progress $\to$ Done). |
| `assign_project_member` | Write | **Level A** | `Founder`, `Super Admin`, `Project Manager` | Adds staff member to project workspace. |

---

## 4. Founder Orchestrator Dispatch Tools (`founder_orchestrator`)

| Tool Name | Type | Level | Required Roles | Purpose / Description |
| :--- | :---: | :---: | :--- | :--- |
| `dispatch_hr_agent` | Orchestration | **Level A** | `Founder`, `Super Admin` | Dispatches task context to HR Specialist and returns subagent output. |
| `dispatch_crm_agent` | Orchestration | **Level A** | `Founder`, `Super Admin` | Dispatches task context to CRM Specialist and returns subagent output. |
| `dispatch_project_agent`| Orchestration | **Level A** | `Founder`, `Super Admin` | Dispatches task context to Project Specialist and returns subagent output. |
| `generate_executive_summary` | Synthesis | **Level A** | `Founder`, `Super Admin` | Synthesizes revenue, project delivery, and headcount metrics. |
