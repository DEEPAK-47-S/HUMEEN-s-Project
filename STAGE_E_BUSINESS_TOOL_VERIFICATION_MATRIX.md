# HUMEEN OS — Stage E Business Tool Verification Matrix

- **Repository**: `DEEPAK-47-S/HUMEEN-s-Project`
- **Total Registered Tools**: 30 (16 Canonical Read Tools + 14 Business Write Tools)
- **Status Date**: 2026-11-27
- **Verification Harness**: `tests/test_stage_c_agents.py` & `tests/test_stage_e_all_business_tools.py`

---

## 1. Business Write Tools Matrix (14 Tools: 8 Level A, 6 Level B)

| # | Tool Name | Department / Agent | Level | Permission Required | Branch / Company Scope | Actual Business Service Called | DB Mutation Verified | Idempotency / Duplicate Guard | Approval Lifecycle Tested | Test Status |
| :-: | :--- | :--- | :-: | :--- | :--- | :--- | :--- | :--- | :--- | :-: |
| 1 | `apply_leave` | HR (`hr_specialist`) | **Level A** | Employee / HR Manager | Scoped to Employee branch | `leave_service.apply_leave` | `LeaveApplication` created with status `Pending` | Duplicate submission handled | N/A (Level A) | **VERIFIED** |
| 2 | `create_lead` | CRM (`crm_specialist`) | **Level A** | Sales Executive / Manager | Company + Branch | `crm_service.create_lead` | `Lead` created in DB with estimated value | Distinct lead ID generated | N/A (Level A) | **VERIFIED** |
| 3 | `update_lead` | CRM (`crm_specialist`) | **Level A** | Sales Executive / Manager | Company + Branch | `_audit`, direct ORM commit | Fields (`priority`, `value`) updated; audit log | Idempotent updates | N/A (Level A) | **VERIFIED** |
| 4 | `move_lead_stage` | CRM (`crm_specialist`) | **Level A** | Sales Executive / Manager | Company + Branch | `crm_service.move_lead_stage` | `Lead.stage_id` & `status` transitioned | Idempotent stage transitions | N/A (Level A) | **VERIFIED** |
| 5 | `create_task` | PM (`project_specialist`) | **Level A** | Project Manager / Team Lead | Company + Project branch | `project_service.create_task` | `ProjectTask` created in DB | Distinct task ID generated | N/A (Level A) | **VERIFIED** |
| 6 | `update_task` | PM (`project_specialist`) | **Level A** | Project Manager / Team Lead | Company + Project branch | `project_service.update_task` | `status` & `completion_pct` updated | Idempotent updates | N/A (Level A) | **VERIFIED** |
| 7 | `assign_project_member` | PM (`project_specialist`) | **Level A** | Project Manager / Team Lead | Company + Project branch | Direct ORM + Audit | `ProjectMember` created in DB | Re-run returns `ALREADY_ASSIGNED` | N/A (Level A) | **VERIFIED** |
| 8 | `update_milestone` | PM (`project_specialist`) | **Level A** | Project Manager / Team Lead | Company + Project branch | Direct ORM + Audit | `ProjectMilestone.status` updated | Idempotent updates | N/A (Level A) | **VERIFIED** |
| 9 | `approve_leave_application` | HR (`hr_specialist`) | **Level B** | Founder / Super Admin | Company + Employee branch | `leave_service.process_leave_approval` | `LeaveApplication.status` -> `Approved` | Re-approval blocked with HTTP 400 | Full: `PENDING -> APPROVED -> EXECUTED` | **VERIFIED** |
| 10 | `reject_leave_application` | HR (`hr_specialist`) | **Level B** | Founder / Super Admin | Company + Employee branch | `leave_service.process_leave_approval` | `LeaveApplication.status` -> `Rejected` | Re-approval blocked with HTTP 400 | Full: `PENDING -> APPROVED -> EXECUTED` | **VERIFIED** |
| 11 | `approve_attendance_correction` | HR (`hr_specialist`) | **Level B** | Founder / Super Admin | Company + Employee branch | `attendance_service.review_attendance_correction` | `AttendanceCorrection.status` -> `Approved`; record updated | Re-approval blocked with HTTP 400 | Full: `PENDING -> APPROVED -> EXECUTED` | **VERIFIED** |
| 12 | `update_employee_record` | HR (`hr_specialist`) | **Level B** | Founder / Super Admin | Company + Employee branch | Direct ORM + Audit | Employee phone/status updated; Terminate blocked | Re-approval blocked with HTTP 400 | Full: `PENDING -> APPROVED -> EXECUTED` | **VERIFIED** |
| 13 | `create_deal` | CRM (`crm_specialist`) | **Level B** | Founder / Super Admin | Company + Branch | `crm_service.ensure_default_pipeline` + ORM | `Deal` created in DB with financial value | Re-approval blocked with HTTP 400 | Full: `PENDING -> APPROVED -> EXECUTED` | **VERIFIED** |
| 14 | `create_project` | PM (`project_specialist`) | **Level B** | Founder / Super Admin | Company + Branch | `project_service.create_project` | `Project` created in DB with budget & code | Re-approval blocked with HTTP 400 | Full: `PENDING -> APPROVED -> EXECUTED` | **VERIFIED** |

---

## 2. Canonical Read Tools Matrix (16 Tools: All Level A Read-Only)

| # | Tool Name | Agent | Scope | Business Service / Entity | Verified Status |
| :-: | :--- | :--- | :--- | :--- | :-: |
| 1 | `get_employee_summary` | HR | Branch / Company | Headcount, status, department breakdown | **VERIFIED** |
| 2 | `get_attendance_records` | HR | Branch / Company | Present, late, absent counts, overtime hours | **VERIFIED** |
| 3 | `get_leave_balances` | HR | Branch / Company | Allocation, used, remaining balances | **VERIFIED** |
| 4 | `get_recruitment_pipeline` | HR | Branch / Company | Open job requisitions, candidate pipeline | **VERIFIED** |
| 5 | `get_performance_summary` | HR | Branch / Company | Appraisal cycle completion, avg ratings | **VERIFIED** |
| 6 | `get_hr_analytics` | HR | Branch / Company | Consolidated HR executive briefing | **VERIFIED** |
| 7 | `get_leads` | CRM | Branch / Company | Active leads, pipeline values, stages | **VERIFIED** |
| 8 | `search_leads` | CRM | Branch / Company | Substring lead query matching | **VERIFIED** |
| 9 | `get_pipeline_summary` | CRM | Branch / Company | 8-stage pipeline metrics & deal counts | **VERIFIED** |
| 10 | `get_deal_summary` | CRM | Branch / Company | Won/Lost/Open commercial deals | **VERIFIED** |
| 11 | `get_client_details` | CRM | Branch / Company | Converted client accounts & contracts | **VERIFIED** |
| 12 | `get_projects` | PM | Branch / Company | Project list, status, budgets | **VERIFIED** |
| 13 | `get_project_progress` | PM | Branch / Company | Milestones, task completion percentage | **VERIFIED** |
| 14 | `get_overdue_tasks` | PM | Branch / Company | Tasks past due date | **VERIFIED** |
| 15 | `get_team_workload` | PM | Branch / Company | Task assignment distribution per employee | **VERIFIED** |
| 16 | `get_daily_work_reports` | PM | Branch / Company | Daily engineer DWR logs & blockers | **VERIFIED** |

---

## 3. Tool Safety & Policy Invariants Verified

1. **Level C Absolute Ban**:
   - Any attempt to invoke salary alteration, employee termination, direct raw SQL, or OS shell execution (`os.system`, `subprocess`) is intercepted by `AIGuardrails` and rejected with `AIPermissionDeniedException`.
2. **Branch Isolation**:
   - Non-founder users attempting to read or write entities outside their assigned branch (e.g. Chennai user targeting Coimbatore record) are blocked by `AIGuardrails.validate_branch_access`.
3. **Self-Approval Prohibition**:
   - When a Founder initiates an action requiring Level B approval, they cannot approve it themselves (`HTTP 403 Forbidden`).
4. **Post-Execution Idempotency**:
   - Re-approving an already `EXECUTED` approval returns `HTTP 400 Bad Request`.
