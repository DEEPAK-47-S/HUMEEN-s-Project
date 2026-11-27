# HUMEEN OS — AI Tool Capability Matrix (Post-Stage C Remediation)

**Updated:** 2026-11-27  
**Audited Codebase:** `backend/app/ai/tools/`, `backend/app/ai/orchestrator.py`, `backend/app/ai/policies.py`

---

## 1. Read Operations Inventory (16 Registered Tools — `LEVEL_A`)

All 16 read-only tools are registered in `TOOL_REGISTRY` (`backend/app/ai/tools/__init__.py`), expose flat OpenAI Responses API schemas in `RESPONSES_TOOL_SCHEMAS`, use canonical case-insensitive Title Case matching via `app/ai/tools/common.py`, and enforce strict `company_id` + non-founder `branch_id` isolation.

| Domain | Tool Name | Location | Policy Level | RBAC Roles Allowed | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **HR** | `get_employee_summary` | `hr_tools.py:33` | `LEVEL_A` | `HR_AGENT_ROLES` | **Verified** (`Active`, `On-Leave`, `Terminated`/`Resigned` + company-scoped `Branch.company_id`) |
| **HR** | `get_attendance_records` | `hr_tools.py:87` | `LEVEL_A` | `HR_AGENT_ROLES` | **Verified** (`Present`, `Half-Day`, `Absent`, `Late`; identical `date_from`/`date_to` bounds on `total_overtime_hours`) |
| **HR** | `get_leave_balances` | `hr_tools.py:147` | `LEVEL_A` | `HR_AGENT_ROLES` | **Verified** (`Pending` leave counts + company/branch balance isolation) |
| **HR** | `get_recruitment_pipeline` | `hr_tools.py:215` | `LEVEL_A` | `HR_AGENT_ROLES` | **Verified** (`Hired`, `Screening`; `Candidate` scoped by `company_id` and `JobApplication -> JobOpening.branch_id`) |
| **HR** | `get_performance_summary` | `hr_tools.py:272` | `LEVEL_A` | `HR_AGENT_ROLES` | **Verified** (`Completed`/`Finalized` counts + numeric `EmployeeReview.manager_score` average) |
| **HR** | `get_hr_analytics` | `hr_tools.py:335` | `LEVEL_A` | `HR_AGENT_ROLES` | **Verified** (Propagates `branch_id` and canonical metrics across headcount, attendance, recruitment) |
| **CRM** | `get_leads` | `crm_tools.py:19` | `LEVEL_A` | `CRM_AGENT_ROLES` | **Verified** (Excludes archived leads; filters `company_id` & `branch_id`) |
| **CRM** | `search_leads` | `crm_tools.py:71` | `LEVEL_A` | `CRM_AGENT_ROLES` | **Verified** (Case-insensitive fuzzy match within company & branch scope) |
| **CRM** | `get_pipeline_summary` | `crm_tools.py:119` | `LEVEL_A` | `CRM_AGENT_ROLES` | **Verified** (`SalesPipeline.company_id` filtered across 8 stages, non-archived leads) |
| **CRM** | `get_deal_summary` | `crm_tools.py:177` | `LEVEL_A` | `CRM_AGENT_ROLES` | **Verified** (`Won`, `Open`, `Lost` deal counts and INR sums strictly scoped by company & branch) |
| **CRM** | `get_client_details` | `crm_tools.py:221` | `LEVEL_A` | `CRM_AGENT_ROLES` | **Verified** (`Client.company_id` & `branch_id` isolation) |
| **Projects** | `get_projects` | `project_tools.py:25` | `LEVEL_A` | `PROJECT_AGENT_ROLES` | **Verified** (`Project.company_id` & `branch_id` isolation) |
| **Projects** | `get_project_progress` | `project_tools.py:74` | `LEVEL_A` | `PROJECT_AGENT_ROLES` | **Verified** (`Completed`/`Approved`, `In Progress`/`Under Review`/`Revision Required`, `Not Started`/`Assigned`) |
| **Projects** | `get_overdue_tasks` | `project_tools.py:130` | `LEVEL_A` | `PROJECT_AGENT_ROLES` | **Verified** (Excludes terminal `Completed`/`Approved`/`Cancelled` tasks) |
| **Projects** | `get_team_workload` | `project_tools.py:174` | `LEVEL_A` | `PROJECT_AGENT_ROLES` | **Verified** (Excludes terminal tasks, joins `Branch.company_id` & `Project.company_id`) |
| **Projects** | `get_daily_work_reports` | `project_tools.py:224` | `LEVEL_A` | `PROJECT_AGENT_ROLES` | **Verified** (Filters `Branch.company_id`, `branch_id`, and `report_date`, counts non-trivial blockers) |

---

## 2. Write Operations Inventory (14 Implemented + 5 Explicitly `NOT_IMPLEMENTED`)

Implemented write tools live in `backend/app/ai/tools/write_tools.py` and delegate directly to ERP domain services (`leave_service`, `attendance_service`, `crm_service`, `project_service`) with `AuditLog` recording.

### 2.1 Implemented Operational & Approval-Gated Write Tools

| Domain | Tool Name | Policy Level | Backend Service / Persistence | Approval Required? | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **HR** | `apply_leave` | `LEVEL_A` | `leave_service.apply_leave` | No (Authorized `HR_AGENT_ROLES`) | **Implemented & Tested** |
| **HR** | `approve_leave_application` | `LEVEL_B` | `leave_service.process_leave_approval` (`Approved`) | **Yes (Founder)** | **Implemented & Tested (End-to-End Execution)** |
| **HR** | `reject_leave_application` | `LEVEL_B` | `leave_service.process_leave_approval` (`Rejected`) | **Yes (Founder)** | **Implemented (Allowlisted in `APPROVED_LEVEL_B_EXECUTORS`)** |
| **HR** | `approve_attendance_correction` | `LEVEL_B` | `attendance_service.review_attendance_correction` | **Yes (Founder)** | **Implemented (Allowlisted in `APPROVED_LEVEL_B_EXECUTORS`)** |
| **HR** | `update_employee_record` | `LEVEL_B` | `Employee` non-comp fields + `EmployeeHistory` + `AuditLog` | **Yes (Founder)** | **Implemented (Rejects termination/salary edits)** |
| **CRM** | `create_lead` | `LEVEL_A` | `crm_service.create_lead` | No (`CRM_AGENT_ROLES`) | **Implemented & Tested** |
| **CRM** | `update_lead` | `LEVEL_A` | `Lead` update + `AuditLog` | No (`CRM_AGENT_ROLES`) | **Implemented & Tested** |
| **CRM** | `move_lead_stage` | `LEVEL_A` | `crm_service.move_lead_stage` | No (`CRM_AGENT_ROLES`) | **Implemented & Tested** |
| **CRM** | `create_deal` | `LEVEL_B` | `Deal` creation + `AuditLog` | **Yes (Founder)** | **Implemented (Allowlisted in `APPROVED_LEVEL_B_EXECUTORS`)** |
| **Projects** | `create_project` | `LEVEL_B` | `project_service.create_project` | **Yes (Founder)** | **Implemented (Tested approval queue & self-approval guard)** |
| **Projects** | `create_task` | `LEVEL_A` | `project_service.create_task` | No (`PROJECT_AGENT_ROLES`) | **Implemented & Tested** |
| **Projects** | `update_task` | `LEVEL_A` | `project_service.update_task` | No (`PROJECT_AGENT_ROLES`) | **Implemented & Tested** |
| **Projects** | `assign_project_member` | `LEVEL_A` | `ProjectMember` assignment + `AuditLog` | No (`PROJECT_AGENT_ROLES`) | **Implemented & Tested** |
| **Projects** | `update_milestone` | `LEVEL_A` | `ProjectMilestone` update + `AuditLog` | No (`PROJECT_AGENT_ROLES`) | **Implemented & Tested** |

### 2.2 Explicitly `NOT_IMPLEMENTED` High-Risk Operations (`LEVEL_B`)

| Operation | Tool Name | Status | Reason / Dependency |
| :--- | :--- | :--- | :--- |
| Convert candidate to employee | `convert_candidate_to_employee` | **NOT_IMPLEMENTED** | Excluded from `TOOL_REGISTRY` and `APPROVED_LEVEL_B_EXECUTORS` |
| Update employee salary | `update_employee_salary` | **NOT_IMPLEMENTED** | Phase 4 Payroll / Compensation controls not built |
| Terminate employee | `terminate_employee` | **NOT_IMPLEMENTED** | Excluded pending formal offboarding policy sign-off |
| Publish payroll run | `publish_payroll` | **NOT_IMPLEMENTED** | Phase 4 Payroll module not built |
| Approve payment / voucher | `approve_payment` | **NOT_IMPLEMENTED** | Phase 4–5 Finance module not built |

### 2.3 Forbidden Operations (`LEVEL_C`)
- `execute_raw_sql`, `run_shell_command`, `exec_python`: permanently denied (`403 AIPermissionDeniedException`) across `ToolPolicy`, `AIGuardrails`, and `execute_tool`.

---

## 3. Orchestrator Delegation Tools (`FounderOrchestrator`)

Executed inside `AIRunner._run_agent_execution` via real OpenAI Responses function calls with full `AIAgentExecution` parent-child linkage (`parent_execution_id`) and `AIToolExecution` trace logging:
- `dispatch_hr_agent` -> Delegates sub-query to `hr_specialist`
- `dispatch_crm_agent` -> Delegates sub-query to `crm_specialist`
- `dispatch_project_agent` -> Delegates sub-query to `project_specialist`
- `generate_executive_summary` -> Executes atomic HR + CRM + Project executive rollup and logs `AIToolExecution` (`SUCCESS`)
