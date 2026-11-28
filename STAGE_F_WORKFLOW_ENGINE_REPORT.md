# HUMEEN OS — Stage F: Workflow Engine Architecture Report

- **System**: HUMEEN OS Unified ERP & OpenAI Multi-Agent Platform
- **Stage**: F — Autonomous Company Operations
- **Date**: 2026-11-28
- **Status**: **VERIFIED (Code, Schema & Automated Tests)**

---

## 1. Architecture Overview

The Stage F Autonomous Workflow Engine enables durable, DAG-ordered, multi-step, approval-governed company workflows across all HUMEEN OS departments.

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           AUTONOMOUS WORKFLOW ENGINE                             │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│   [Workflow Definition] (DRAFT → ACTIVE → ARCHIVED)                             │
│         │                                                                       │
│         ├── WorkflowStep 1 (Order 1, Level A, Tool: search_leads)               │
│         ├── WorkflowStep 2 (Order 2, Level A, Tool: create_lead, deps: [1])    │
│         └── WorkflowStep 3 (Order 3, Level A, Tool: create_task, deps: [2])     │
│                                                                                 │
│   [Trigger] (MANUAL | SCHEDULED | EVENT)                                        │
│         │                                                                       │
│         ▼                                                                       │
│   [Workflow Run] (PENDING → RUNNING → COMPLETED | FAILED | WAITING_APPROVAL)    │
│         │                                                                       │
│         ├── WorkflowStepRun 1: PENDING → RUNNING → COMPLETED                    │
│         ├── WorkflowStepRun 2: PENDING → RUNNING → COMPLETED                    │
│         └── WorkflowStepRun 3: PENDING → RUNNING → COMPLETED                    │
│                                                                                 │
│   [Governance Layer]                                                            │
│         ├── Level A Steps: Execute immediately via TOOL_REGISTRY                │
│         └── Level B Steps: Pause (WAITING_APPROVAL) → AIApproval → Resume       │
│                                                                                 │
│   [Scheduler Layer]                                                             │
│         ├── ScheduledJob: Cron expressions, due job discovery                   │
│         └── Status: OPERATIONAL (Redis live) | BLOCKED_BY_INFRASTRUCTURE        │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Database Schema (Alembic Migration `a1b2c3d4e5f6`)

1. **`workflow_definitions`**: Reusable workflow templates with company scoping, category, priority, trigger configuration, and concurrency limits.
2. **`workflow_steps`**: Ordered steps defining agent assignment, tool target, parameter templates, dependency arrays (`depends_on_json`), retry policies, and parallel-safety flags.
3. **`workflow_runs`**: Execution instances tracking lifecycle status, started/completed timestamps, idempotency keys, error messages, and context snapshots.
4. **`workflow_step_runs`**: Granular per-step execution records with attempt counters, input/output JSON payloads, and links to `ai_agent_executions` and `ai_approvals`.
5. **`scheduled_jobs`**: Persistent schedules storing 5-field cron expressions, next/last run timestamps, and execution status.

---

## 3. Key Capabilities & Safety Controls

- **Topological Dependency Resolution**: Steps execute strictly when all prerequisites in `depends_on_json` have reached `COMPLETED`. Circular dependencies are detected and rejected at activation.
- **Strict Tool Layer Enforcement**: All business operations execute through canonical `TOOL_REGISTRY` functions (`execute_tool`). The engine generates zero raw SQL and performs zero unrestricted ORM mutations.
- **Level B Approval Passthrough**: If a step invokes a Level B tool (e.g. `create_deal`, `create_project`), the engine automatically creates an `AIApproval` request and transitions the run to `WAITING_APPROVAL`. After human approval, `resume_after_approval()` continues execution safely.
- **Idempotency Protection**: Runs and step runs verify idempotency keys to prevent duplicate executions during network retries or concurrent calls.
- **Bounded Exponential Backoff**: Step failures retry up to `retry_max` with capped backoff delays before marking the run as `FAILED`.
- **Honest Scheduler State**: When the Redis broker is offline, `WorkflowScheduler` reports `BLOCKED_BY_INFRASTRUCTURE` rather than fabricating background execution. Manual synchronous runs remain fully functional.
