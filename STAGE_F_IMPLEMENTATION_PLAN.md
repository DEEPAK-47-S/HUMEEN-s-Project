# HUMEEN OS — Stage F: Autonomous Company Operations — Implementation Plan

- **System**: HUMEEN OS Unified ERP & OpenAI Multi-Agent Platform
- **Stage**: F — Autonomous Company Operations
- **Baseline**: Stage E Code-Level Accepted (Git `e8d6bf03285d1a2514386398dcab1ef213338d6d`)
- **Created**: 2026-11-27

---

## 1. Repository Audit Summary

### 1.1 Existing Reusable Components (DO NOT RECREATE)

| Component | Location | Reuse Strategy |
| :--- | :--- | :--- |
| **SQLAlchemy Base & Engine** | `backend/app/database/session.py` | Extend with new workflow models |
| **AI Models** (Conversations, Executions, Tool Executions, Events, Approvals, Usage) | `backend/app/models/ai.py` | Reuse as parent execution tracking; add workflow-specific models |
| **16 Canonical Read Tools** | `backend/app/ai/tools/{hr,crm,project}_tools.py` | Call directly from workflow steps |
| **14 Business Write Tools** | `backend/app/ai/tools/write_tools.py` | Call directly from workflow steps |
| **Tool Registry & Schemas** | `backend/app/ai/tools/__init__.py` | Extend with new workflow-dispatch tools |
| **FounderOrchestrator** | `backend/app/ai/orchestrator.py` | Extend delegation targets |
| **HR/CRM/Project Specialist Agents** | `backend/app/ai/agents/{hr,crm,project}_agent.py` | Reuse for department delegation |
| **Agent Registry** | `backend/app/ai/registry.py` | Update status model; register new automation agent |
| **AIRunner** | `backend/app/ai/runner.py` | Reuse for agent execution within workflows |
| **AIExecutionContext** | `backend/app/ai/context.py` | Reuse as context for workflow step execution |
| **AIGuardrails** | `backend/app/ai/guardrails.py` | Enforce on every workflow tool call |
| **ToolPolicy (Level A/B/C)** | `backend/app/ai/policies.py` | Enforce approval governance within workflows |
| **ApprovalService** | `backend/app/ai/services/approval_service.py` | Reuse for Level B workflow steps |
| **ExecutionService** | `backend/app/ai/services/execution_service.py` | Reuse for execution record creation |
| **BudgetService** | `backend/app/ai/services/budget_service.py` | Pre-check budgets before AI-powered workflow steps |
| **Celery Worker** | `backend/app/tasks/worker.py` | Extend with workflow scheduler tasks |
| **ERP Services** | `backend/app/services/{crm,project,leave,attendance,hrms,performance}_service.py` | Call from workflow steps via validated tool layer |
| **ERP Models** | `backend/app/models/{crm,projects,employee,leave,attendance,performance,hrms}.py` | Query for workflow data; never bypass service layer |
| **Frontend Founder Pages** | `frontend/src/pages/founder/*.tsx` | Extend with workflow management views |
| **FounderSubNav** | `frontend/src/components/layout/FounderSubNav.tsx` | Add workflow navigation entries |
| **AI API Service** | `frontend/src/services/aiApi.ts` | Extend with workflow API calls |
| **AI Types** | `frontend/src/types/ai.ts` | Extend with workflow type definitions |
| **Alembic Migration Chain** | 4 existing migrations (Phase1 → Phase2 → Phase3 → StageB) | Append new migration `stage_f_autonomous_workflows` |

### 1.2 Identified Gaps (New Capabilities Required)

| Gap | Description | Phase |
| :--- | :--- | :--- |
| **Workflow Definition Model** | No persistent workflow/step/trigger definitions exist | F2 |
| **Workflow Execution Engine** | No step-by-step execution engine with dependency ordering | F2 |
| **Trigger System** | No time-based, event-based, or on-demand trigger system | F2 |
| **Workflow Step Dependencies** | No DAG-based step dependency resolution | F2 |
| **Retry & Recovery** | Celery tasks exist but no exponential backoff / dead-letter handling for workflows | F2/F5 |
| **Agent Status Granularity** | Registry uses ACTIVE/NOT_READY/DISABLED; needs AVAILABLE/CONFIGURED/EXECUTABLE/BLOCKED | F3 |
| **Parallel Step Execution** | No safe parallel-step execution with shared state guards | F3 |
| **Company Workflow Definitions** | No pre-built business workflow templates (Lead Processing, HR Ops, etc.) | F4 |
| **Periodic Scheduler** | Celery beat configuration exists but no business-aware scheduling layer | F5 |
| **Dead-Letter Queue** | No permanent failure handling | F5 |
| **Workflow UI Pages** | No Workflow Overview, Active Executions, Scheduled Jobs, or Failed Tasks views | F7 |
| **Workflow API Endpoints** | No REST endpoints for workflow CRUD, execution, or monitoring | F7 |

### 1.3 Existing Alembic Migration Chain

```
6399ddb2bfa4  Phase 1: Core (companies, branches, users, employees, roles)
  ↓
6ce6bdeb8c37  Phase 2: CRM & Projects
  ↓
f2839f85ff3b  Phase 3: HRMS, Attendance, Leave, Performance
  ↓
807fb55feeb5  Stage B: AI Foundation (conversations, executions, tools, events, approvals, usage, budgets)
  ↓
[NEW] stage_f    Stage F: Autonomous Workflows (workflow definitions, steps, triggers, runs, scheduled jobs)
```

---

## 2. Architecture Decisions

### 2.1 Workflow Engine Design

```
┌─────────────────────────────────────────────────────────────────┐
│                    WORKFLOW LIFECYCLE                            │
│                                                                 │
│  DRAFT → ACTIVE → (Trigger fires) → RUNNING                    │
│                                       ├── Step 1 (PENDING)      │
│                                       │   ├── RUNNING           │
│                                       │   └── COMPLETED ────┐   │
│                                       ├── Step 2 (PENDING)   │   │
│                                       │   ├── depends_on: [1]│   │
│                                       │   ├── RUNNING        │   │
│                                       │   └── COMPLETED      │   │
│                                       └── ...                    │
│                                                                 │
│  Terminal States: COMPLETED | FAILED | CANCELLED | PAUSED       │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 New Database Tables

| Table | Purpose |
| :--- | :--- |
| `workflow_definitions` | Reusable workflow templates (name, description, company, trigger type, is_active) |
| `workflow_steps` | Ordered steps within a definition (agent_id, tool_name, params_template, depends_on, retry_policy, timeout) |
| `workflow_runs` | Actual execution instances of a workflow (status, started_at, completed_at, trigger_type, error) |
| `workflow_step_runs` | Individual step execution records within a run (step_ref, status, input, output, attempts, error) |
| `scheduled_jobs` | Persistent scheduler configuration (workflow_id, cron_expression, next_run_at, is_enabled) |

### 2.3 Key Constraints

1. **Tool Layer Enforcement**: Workflow steps call existing `TOOL_REGISTRY` functions via `execute_tool()`. No raw SQL or direct ORM mutations from workflow engine.
2. **Approval Passthrough**: Level B tools in workflow steps create `AIApproval` records and pause the workflow run (`WAITING_APPROVAL`). Founder approves through existing `ApprovalService`.
3. **Idempotency**: Each workflow step run has an `idempotency_key`. Re-execution of a completed step is a no-op.
4. **Tenant Isolation**: Every workflow definition and run is scoped to `company_id`. Branch isolation is enforced through `AIExecutionContext`.
5. **Budget Checks**: AI-powered steps pre-check `BudgetService` before invoking OpenAI.

---

## 3. Implementation Milestones

### Milestone 1: Database Schema & Workflow Models (Phase F2a)

**Files to create:**
- `backend/app/models/workflow.py` — SQLAlchemy models
- `backend/alembic/versions/xxxx_stage_f_autonomous_workflows.py` — Migration

**Models:**
- `WorkflowDefinition`: id, company_id, name, description, trigger_type (MANUAL/SCHEDULED/EVENT), trigger_config_json, is_active, created_by, created_at, updated_at
- `WorkflowStep`: id, workflow_id, step_order, name, description, agent_id, tool_name, params_template_json, depends_on_json (list of step IDs), execution_level (LEVEL_A/LEVEL_B), retry_max, retry_delay_seconds, timeout_seconds, is_parallel_safe
- `WorkflowRun`: id, workflow_id, company_id, branch_id, triggered_by, trigger_type, status (PENDING/RUNNING/COMPLETED/FAILED/CANCELLED/PAUSED/WAITING_APPROVAL), started_at, completed_at, error_message, idempotency_key, parent_run_id, execution_context_json
- `WorkflowStepRun`: id, run_id, step_id, step_order, status, input_json, output_json, error_message, attempts, max_attempts, started_at, completed_at, agent_execution_id, approval_id, idempotency_key
- `ScheduledJob`: id, company_id, workflow_id, name, cron_expression, next_run_at, last_run_at, last_run_status, is_enabled, created_by, created_at

### Milestone 2: Workflow Engine Core (Phase F2b)

**Files to create:**
- `backend/app/ai/workflow_engine.py` — Core engine

**Responsibilities:**
1. `create_workflow()` — Validate and persist workflow definition + steps
2. `activate_workflow()` — Transition DRAFT → ACTIVE with validation
3. `start_workflow_run()` — Create run record, resolve step dependencies (topological sort), begin execution
4. `execute_step()` — Execute a single step via tool layer with context, retry, timeout
5. `advance_run()` — After step completion, resolve next ready steps, check if run is complete
6. `handle_step_failure()` — Retry with exponential backoff or fail the run
7. `pause_for_approval()` — Pause run when Level B tool requires approval
8. `resume_after_approval()` — Resume paused run after founder approval
9. `cancel_run()` — Cancel running workflow and mark incomplete steps as CANCELLED
10. `get_run_status()` — Return full run + step status tree

### Milestone 3: Agent Status Enhancement (Phase F3a)

**Files to modify:**
- `backend/app/ai/registry.py` — Add granular agent status

**New Status Enum:**
- `AVAILABLE` — Agent entry exists in registry
- `CONFIGURED` — Agent has tools and policies assigned
- `EXECUTABLE` — Agent is configured AND OpenAI is enabled AND key is present
- `BLOCKED` — Agent lacks required infrastructure (Redis, MySQL, etc.)
- `DISABLED` — Explicitly disabled by admin

### Milestone 4: Department Agent Delegation Enhancement (Phase F3b)

**Files to modify:**
- `backend/app/ai/orchestrator.py` — Extend delegation logic
- `backend/app/ai/runner.py` — Add workflow-aware execution

**New Capabilities:**
- Orchestrator can break founder requests into multi-step workflow tasks
- Parallel execution of independent steps across different departments
- Dependency-aware sequential execution for related steps
- Result aggregation from multiple department agents

### Milestone 5: Company Workflow Templates (Phase F4)

**File to create:**
- `backend/app/ai/workflow_templates.py` — Pre-built workflow definitions

**Initial Workflows:**

1. **New Lead Processing** (3 steps)
   - Step 1: `create_lead` or `search_leads` (CRM Agent, Level A)
   - Step 2: `move_lead_stage` to Qualification (CRM Agent, Level A, depends_on: Step 1)
   - Step 3: `create_task` for follow-up (Project Agent, Level A, depends_on: Step 1)

2. **Lead Follow-up Monitoring** (3 steps)
   - Step 1: `get_leads` with overdue filter (CRM Agent, Level A)
   - Step 2: `create_task` for each overdue lead (Project Agent, Level A, depends_on: Step 1)
   - Step 3: Aggregate and log results (Orchestrator, depends_on: Step 2)

3. **Project Deadline Monitoring** (3 steps)
   - Step 1: `get_overdue_tasks` (Project Agent, Level A)
   - Step 2: `get_project_progress` for affected projects (Project Agent, Level A, depends_on: Step 1)
   - Step 3: Compile report summary (Orchestrator, depends_on: Step 1 + Step 2)

4. **HR Operations Digest** (4 steps)
   - Step 1: `get_leave_balances` pending applications (HR Agent, Level A)
   - Step 2: `get_attendance_records` anomalies (HR Agent, Level A, parallel with Step 1)
   - Step 3: `get_employee_summary` headcount (HR Agent, Level A, parallel with Step 1)
   - Step 4: Compile HR digest (Orchestrator, depends_on: Steps 1+2+3)

5. **Daily Founder Report** (5 steps)
   - Step 1: `get_pipeline_summary` (CRM Agent, Level A)
   - Step 2: `get_overdue_tasks` (Project Agent, Level A, parallel)
   - Step 3: `get_leave_balances` (HR Agent, Level A, parallel)
   - Step 4: `get_attendance_records` (HR Agent, Level A, parallel)
   - Step 5: Compile executive summary (Orchestrator, depends_on: Steps 1-4)

6. **Customer Support Workflow** (3 steps)
   - Step 1: Register support request as task (Project Agent, Level A)
   - Step 2: Assign to department via `update_task` (Project Agent, Level A, depends_on: Step 1)
   - Step 3: Track and log status (Orchestrator, depends_on: Step 2)

### Milestone 6: Scheduler & Background Tasks (Phase F5)

**Files to modify/create:**
- `backend/app/tasks/worker.py` — Add workflow scheduler tasks
- `backend/app/tasks/scheduler.py` — Celery beat schedule configuration
- `backend/app/ai/workflow_scheduler.py` — Business-aware scheduler service

**Celery Tasks:**
- `humeen.tasks.run_scheduled_workflow` — Execute workflow on schedule
- `humeen.tasks.check_stale_workflow_runs` — Recover hung/stale runs
- `humeen.tasks.workflow_step_retry` — Retry failed steps with backoff
- `humeen.tasks.dead_letter_handler` — Mark permanently failed runs

**When Redis is unavailable**: All scheduler endpoints return `BLOCKED_BY_INFRASTRUCTURE` status. No background execution is attempted.

### Milestone 7: Governance & Safety (Phase F6)

**Files to modify:**
- `backend/app/ai/guardrails.py` — Add workflow-specific validations
- `backend/app/ai/policies.py` — Add workflow tool policy entries

**New Guards:**
- Workflow step cannot bypass Level B approval requirements
- Workflow cannot self-approve its own approval requests
- Workflow step retry count is bounded (max 3)
- Workflow execution timeout (default 300s per step, 1800s per run)
- Cross-company workflow isolation enforced at every step
- Secrets redacted from step output logs

### Milestone 8: REST API Endpoints (Phase F7a)

**File to modify:**
- `backend/app/api/v1/ai.py` — Add workflow API routes

**Endpoints:**
| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/ai/workflows` | List workflow definitions (company-scoped) |
| `POST` | `/api/v1/ai/workflows` | Create workflow definition |
| `GET` | `/api/v1/ai/workflows/{id}` | Get workflow detail with steps |
| `PUT` | `/api/v1/ai/workflows/{id}/activate` | Activate a draft workflow |
| `PUT` | `/api/v1/ai/workflows/{id}/deactivate` | Deactivate a workflow |
| `POST` | `/api/v1/ai/workflows/{id}/run` | Trigger a manual workflow run |
| `GET` | `/api/v1/ai/workflow-runs` | List workflow runs (company-scoped) |
| `GET` | `/api/v1/ai/workflow-runs/{id}` | Get run detail with step statuses |
| `POST` | `/api/v1/ai/workflow-runs/{id}/cancel` | Cancel a running workflow |
| `POST` | `/api/v1/ai/workflow-runs/{id}/resume` | Resume a paused (approval-waiting) workflow |
| `GET` | `/api/v1/ai/scheduled-jobs` | List scheduled jobs |
| `POST` | `/api/v1/ai/scheduled-jobs` | Create scheduled job |
| `PUT` | `/api/v1/ai/scheduled-jobs/{id}` | Update scheduled job |
| `DELETE` | `/api/v1/ai/scheduled-jobs/{id}` | Delete scheduled job |
| `GET` | `/api/v1/ai/workflow-summary` | Dashboard summary (active, running, failed, scheduled counts) |

### Milestone 9: Founder Command Center UI Extensions (Phase F7b)

**Files to create:**
- `frontend/src/pages/founder/WorkflowOverviewPage.tsx`
- `frontend/src/pages/founder/WorkflowDetailPage.tsx`
- `frontend/src/pages/founder/ScheduledJobsPage.tsx`
- `frontend/src/pages/founder/CompanyOperationsPage.tsx`

**Files to modify:**
- `frontend/src/App.tsx` — Add routes
- `frontend/src/components/layout/FounderSubNav.tsx` — Add nav entries
- `frontend/src/services/aiApi.ts` — Add API functions
- `frontend/src/types/ai.ts` — Add types

### Milestone 10: Tests & Verification (Phase F8)

**Files to create:**
- `backend/tests/test_stage_f_workflow_engine.py` — Workflow engine tests
- `backend/tests/test_stage_f_scheduled_execution.py` — Scheduler and background tests
- `frontend/src/tests/WorkflowOverview.test.tsx` — UI tests

**Test Categories:**
1. Workflow definition CRUD and validation
2. Step dependency resolution (topological sort)
3. Workflow run lifecycle (PENDING → RUNNING → COMPLETED)
4. Level B approval pause and resume
5. Step retry with bounded exponential backoff
6. Idempotent step execution
7. Failure recovery and cancellation
8. Tenant/branch isolation
9. Agent permission enforcement
10. Scheduled job creation and next-run calculation
11. Stale run recovery
12. Dead-letter handling
13. Dashboard API integration
14. Parallel step safety

### Milestone 11: Documentation (Phase F9)

**Files to create:**
- `STAGE_F_WORKFLOW_ENGINE_REPORT.md`
- `STAGE_F_AUTOMATION_VERIFICATION.md`
- `STAGE_F_SECURITY_REVIEW.md`
- `STAGE_F_FINAL_ACCEPTANCE_REPORT.md`

**Files to update:**
- `PROJECT_STATUS.md`
- `TASK_TRACKER.md`

---

## 4. Execution Order

```
Milestone 1  → Database schema (foundation for everything)
Milestone 2  → Workflow engine (core execution logic)
Milestone 3  → Agent status enhancement (dependency for Milestone 4)
Milestone 4  → Department delegation (dependency for Milestone 5)
Milestone 5  → Company workflow templates (depends on 2+4)
Milestone 6  → Scheduler (depends on 2)
Milestone 7  → Governance (parallel with 5+6)
Milestone 8  → REST API (depends on 2+5+6)
Milestone 9  → Frontend UI (depends on 8)
Milestone 10 → Tests (after all implementation)
Milestone 11 → Documentation (after tests pass)
```

---

## 5. Strict Constraints

1. **No existing module recreation**: All ERP services, AI tools, models, auth, RBAC remain untouched.
2. **No fake AI execution**: Workflow steps that require OpenAI will honestly report `BLOCKED_BY_INFRASTRUCTURE` when key is absent.
3. **No fabricated metrics**: Dashboard shows only real database query results.
4. **No commit/push**: All work remains in local working tree.
5. **No Stage G**: Implementation stops after Stage F documentation.
6. **Tool layer only**: No raw SQL or direct ORM mutations from workflow engine.
7. **Existing tests preserved**: All 41 backend + 14 frontend tests must continue passing.
