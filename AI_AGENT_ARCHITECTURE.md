# HUMEEN OS — Multi-Agent Architecture & Specialist Agents (Stage C)

## 1. System Overview

Stage C introduces the **OpenAI Multi-Agent Execution Layer** for HUMEEN OS, connecting specialist agents and a central executive orchestrator to real relational database tools across Humeen Technologies' operations in Chennai and Coimbatore.

```
                          ┌────────────────────────┐
                          │  Executive Founder     │
                          └───────────┬────────────┘
                                      │
                         POST /api/v1/ai/chat
                                      ▼
                      ┌────────────────────────────────┐
                      │      Founder Orchestrator      │
                      │  - Intent Routing              │
                      │  - Multi-Agent Synthesis       │
                      │  - Cross-Department Briefings  │
                      └───────┬────────┬────────┬──────┘
                              │        │        │
             ┌────────────────┘        │        └────────────────┐
             ▼                         ▼                         ▼
   ┌───────────────────┐     ┌───────────────────┐     ┌───────────────────┐
   │   HR Specialist   │     │   CRM Specialist  │     │ Project Specialist│
   │      Agent        │     │       Agent       │     │       Agent       │
   └─────────┬─────────┘     └─────────┬─────────┘     └─────────┬─────────┘
             │                         │                         │
             ▼                         ▼                         ▼
   ┌───────────────────┐     ┌───────────────────┐     ┌───────────────────┐
   │     HR Tools      │     │     CRM Tools     │     │   Project Tools   │
   │ - Headcount       │     │ - Leads & Search  │     │ - Project Health  │
   │ - Attendance      │     │ - 8-Stage Pipeline│     │ - Task Overdue    │
   │ - Leave Balances  │     │ - Deals Breakdown │     │ - Team Workload   │
   │ - Recruitment ATS │     │ - Client Details  │     │ - DWR Reports     │
   │ - Appraisals      │     └─────────┬─────────┘     └─────────┬─────────┘
   └─────────┬─────────┘               │                         │
             └─────────────────────────┼─────────────────────────┘
                                       ▼
                       ┌───────────────────────────────┐
                       │   Security & Policy Layer     │
                       │ - Branch Isolation            │
                       │ - Anti-SQL Injection Regex    │
                       │ - Level B Approval Interceptor│
                       │ - Budget & Usage Ledger       │
                       └───────────────┬───────────────┘
                                       ▼
                       ┌───────────────────────────────┐
                       │    HUMEEN OS Relational DB    │
                       │   (MySQL 8.4 / SQLite Test)   │
                       └───────────────────────────────┘
```

---

## 2. Active Agent Roster (Stage C)

| Agent ID | Display Name | Department | Status | Allowed Tools | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `founder_orchestrator` | Founder Orchestrator | Executive | **ACTIVE** | `dispatch_hr_agent`, `dispatch_crm_agent`, `dispatch_project_agent`, `generate_executive_summary` | Central coordinating brain. Intent routing, specialist delegation, cross-department briefings. |
| `hr_specialist` | HR & People Operations Agent | Human Resources | **ACTIVE** | `get_employee_summary`, `get_attendance_records`, `get_leave_balances`, `get_recruitment_pipeline`, `get_performance_summary`, `get_hr_analytics` | Workforce headcount, attendance punches, leave balances, ATS recruitment, performance reviews. |
| `crm_specialist` | CRM & Sales Pipeline Agent | Sales & CRM | **ACTIVE** | `get_leads`, `search_leads`, `get_pipeline_summary`, `get_deal_summary`, `get_client_details` | Lead tracking, 8-stage sales pipeline metrics, deal values in INR, client conversion. |
| `project_specialist` | Project & Engineering Agent | Engineering & Delivery | **ACTIVE** | `get_projects`, `get_project_progress`, `get_overdue_tasks`, `get_team_workload`, `get_daily_work_reports` | Engineering sprints, milestones, task bottlenecks, overdue tickets, developer DWRs. |
| `finance_specialist` | Finance & Accounting Agent | Finance | **NOT_READY** | `[]` | Phase 4 backend dependency. |
| `sales_specialist` | Sales Operations Agent | Sales | **NOT_READY** | `[]` | Phase 5 backend dependency. |
| `marketing_specialist`| Marketing Analytics Agent | Marketing | **NOT_READY** | `[]` | Phase 5 backend dependency. |
| `inventory_specialist`| Inventory Agent | Operations | **NOT_READY** | `[]` | Phase 6 backend dependency. |
| `operations_specialist`| Operations Agent | Operations | **NOT_READY** | `[]` | Phase 6 backend dependency. |

---

## 3. Real Tools Inventory

### A. HR Tools (`app/ai/tools/hr_tools.py`)
1. `get_employee_summary`: Aggregates active, on-leave, and terminated headcount grouped by department.
2. `get_attendance_records`: Punctuality metrics, present counts, late arrivals, half-day tallies, overtime hours.
3. `get_leave_balances`: Sample employee leave balances and count of pending leave applications.
4. `get_recruitment_pipeline`: Active job vacancies, applicant counts, and candidate ATS stages.
5. `get_performance_summary`: Performance appraisal cycle progress, review completion percentages, average ratings.
6. `get_hr_analytics`: High-level workforce health briefing combining headcount, attendance, and open vacancies.

### B. CRM Tools (`app/ai/tools/crm_tools.py`)
1. `get_leads`: Filtered lead listings with priority, estimated value, and stage.
2. `search_leads`: Multi-field fuzzy search across company name, contact person, email, or phone.
3. `get_pipeline_summary`: Aggregates leads across all 8 pipeline stages (`NEW`, `CONTACTED`, `QUALIFIED`, `PROPOSAL_SENT`, `NEGOTIATION`, `WON`, `LOST`, `DISQUALIFIED`) with total INR deal values.
4. `get_deal_summary`: Won, open, and lost deals count with total contract values.
5. `get_client_details`: Profiles of converted clients with account managers and lifetime deal value.

### C. Project Tools (`app/ai/tools/project_tools.py`)
1. `get_projects`: Engineering projects with status, progress, deadlines, and budgets.
2. `get_project_progress`: Task breakdown, completion percentages, and milestone delivery for a specific project.
3. `get_overdue_tasks`: Engineering tasks past due date that are not yet marked `COMPLETED`.
4. `get_team_workload`: Active task allocations per engineer to identify bottlenecks.
5. `get_daily_work_reports`: Developer daily work reports (DWR) including blockers, completed tasks, and work hours.

---

## 4. Security, Guardrails & Governance

1. **Branch Isolation (`AIGuardrails.validate_branch_access`)**:
   - Staff users are locked to their assigned `branch_scope` (e.g. Chennai).
   - Attempts to pass a different branch or query cross-branch data raise `AIPermissionDeniedException`.
   - Founder has universal multi-branch access (`is_founder=True`).
2. **Raw SQL Injection Blocker (`AIGuardrails.validate_input_query`)**:
   - Inspects inbound prompts against forbidden SQL patterns (`select ... from`, `drop table`, `insert into`, etc.).
   - Rejects malicious prompt injections before agent execution.
3. **Founder RBAC Protection**:
   - `/api/v1/ai/chat` with `agent_id="founder_orchestrator"` is restricted exclusively to Founders.
   - Non-founder staff requests return `403 Forbidden`.
4. **Human-in-the-Loop Interception (Level B Actions)**:
   - Modifications to core personnel or financial data (e.g. approving leaves, salary adjustments, terminating employees) are intercepted.
   - Execution state transitions to `WAITING_APPROVAL`.
   - Queued in `AIApproval` ledger for explicit Founder review.
5. **Zero-Key Safe Degradation**:
   - When `OPENAI_API_KEY` is not configured, the system returns `status: "NOT_CONFIGURED"` gracefully without crashing the core ERP.

---

## 5. Token Usage & Budget Accounting

- **Ledger Table**: `ai_usage_records` logs user ID, agent ID, conversation ID, model, prompt tokens, completion tokens, and estimated USD cost.
- **Pre-Turn Budget Check**: Validates daily spending against `$10.00` daily cap and `$100.00` monthly cap. If exceeded, halts execution with `AIBudgetExceededException`.
- **Trace Logs**: `ai_agent_executions` and `ai_tool_executions` record millisecond latencies, input arguments, tool outputs, and execution statuses (`COMPLETED`, `WAITING_APPROVAL`, `FAILED`).
