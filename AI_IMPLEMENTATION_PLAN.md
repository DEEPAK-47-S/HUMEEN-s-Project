# HUMEEN OS — OpenAI Multi-Agent Implementation Plan

**Objective**: Extend HUMEEN OS with a production-grade, autonomous OpenAI Multi-Agent platform using the official OpenAI Python Agents SDK and Realtime API (WebRTC).

---

## 1. Architectural Philosophy

1. **Honest Readiness (No Fake Agents)**:
   - Only agents backed by implemented backend services will be marked `ACTIVE` (HR Agent, CRM Agent, Project Agent, Founder Orchestrator).
   - Future domain agents (Finance, Sales, Support, Operations) will be registered with status `NOT_READY` until Phase 4 and Phase 5 backend services are built and verified.
2. **Unified Tool Layer**:
   - Voice assistant (WebRTC) and Text Chat share the exact same underlying Python tool definitions.
3. **Structured Tracing & Budgeting**:
   - Record conversation turns, tool calls, execution times, token counts, and estimated cost against daily/monthly budget caps.

---

## 2. Target Agent Architecture

```
                          ┌────────────────────────────────┐
                          │      Founder Orchestrator      │
                          │   (OpenAI Agents SDK / Router) │
                          └──────────────┬─────────────────┘
                                         │
                 ┌───────────────────────┼───────────────────────┐
                 │                       │                       │
      ┌──────────▼──────────┐ ┌──────────▼──────────┐ ┌──────────▼──────────┐
      │       HR Agent      │ │      CRM Agent      │ │    Project Agent    │
      │   (Status: ACTIVE)  │ │   (Status: ACTIVE)  │ │   (Status: ACTIVE)  │
      └──────────┬──────────┘ └──────────┬──────────┘ └──────────┬──────────┘
                 │                       │                       │
      ┌──────────▼──────────┐ ┌──────────▼──────────┐ ┌──────────▼──────────┐
      │  HR Backend Tools   │ │  CRM Backend Tools  │ │ Project Backend     │
      │ (Recruitment, Leave,│ │ (Leads, Deals,      │ │ (Tasks, DWR,        │
      │  Attendance, Shifts)│ │  Pipeline, Clients) │ │  Milestones, Gantt) │
      └─────────────────────┘ └─────────────────────┘ └─────────────────────┘
                 │                       │                       │
                 └───────────────────────┼───────────────────────┘
                                         │
                          ┌──────────────▼─────────────────┐
                          │      Future Specialist Agents  │
                          │   (Status: NOT_READY / Phase 4)│
                          │ • Finance Agent (Phase 4)      │
                          │ • Operations Agent (Phase 5)   │
                          │ • Support Agent (Phase 5)      │
                          └────────────────────────────────┘
```

---

## 3. Implementation Stages

### Stage A: Audit, Security & Credential Hardening (COMPLETED)
- [x] Complete project audit of models, routers, migrations, and services.
- [x] Remove default credentials from public `README.md`.
- [x] Guard `seed.py` with production secret requirements.
- [x] Verify backend test suites and frontend Vite build.
- [x] Document SQLite local vs MySQL 8.4 production reality.
- [x] Generate `AI_IMPLEMENTATION_AUDIT.md`, `AI_SECURITY_REVIEW.md`, `AI_IMPLEMENTATION_PLAN.md`, `AI_IMPLEMENTATION_TASKS.md`.

### Stage B: AI Foundation Layer
- [ ] Install / configure OpenAI SDK & Agents SDK dependencies.
- [ ] Create `backend/app/ai/` core infrastructure:
  - `config.py`: Environment settings, model IDs, rate limits, budgets.
  - `registry.py`: Agent registry with status (`ACTIVE`, `NOT_READY`, `DISABLED`).
  - `schemas/`: Pydantic schemas for conversations, agent turns, tool calls, approvals.
  - `models/ai.py`: SQLAlchemy models for `AIConversation`, `AIMessage`, `AIAgent`, `AIAgentExecution`, `AIToolExecution`, `AIApproval`, `AIUsageRecord`.
  - Alembic migration for AI database tables.
  - `usage_tracker.py`: Token & budget estimation.
  - `tracing.py`: OpenTelemetry / Agents SDK tracing integration.

### Stage C: Existing-Module Specialist Agents & Tools
- [ ] **HR Agent & Tools** (`backend/app/ai/agents/hr_agent.py`, `backend/app/ai/tools/hr_tools.py`):
  - `get_headcount_summary`, `get_attendance_records`, `get_leave_balances`, `get_recruitment_pipeline`, `get_probation_employees`.
- [ ] **CRM Agent & Tools** (`backend/app/ai/agents/crm_agent.py`, `backend/app/ai/tools/crm_tools.py`):
  - `get_leads`, `create_lead`, `get_pipeline_stages`, `get_deals_summary`, `get_clients`.
- [ ] **Project Agent & Tools** (`backend/app/ai/agents/project_agent.py`, `backend/app/ai/tools/project_tools.py`):
  - `get_projects`, `get_project_progress`, `get_overdue_tasks`, `create_task`, `get_daily_work_reports`.
- [ ] **Founder Orchestrator** (`backend/app/ai/orchestrator.py`):
  - Intent classification, agent routing, tool call aggregation, multi-agent handoffs.

### Stage D: Founder AI Command Center (React UI)
- [ ] Build `/founder/ai-command-center` in React with white & blue enterprise styling:
  - **A. AI Conversation Window**: Text input, streaming responses, turn execution cards.
  - **B. Live Agent Activity**: Real-time visualization of agent handoffs and tool execution.
  - **C. Approvals Tray**: Action cards with "Approve" / "Reject" buttons.
  - **D. Agent Catalog**: Cards showing status (`ACTIVE` vs `NOT_READY`).
  - **E. Usage & Cost Metrics**: Real-time token counts, request counts, estimated costs.

### Stage E: Realtime Voice Agent (WebRTC)
- [ ] Backend ephemeral session token endpoint (`/api/v1/ai/voice/session`).
- [ ] WebRTC browser client in React with microphone permission handling.
- [ ] Tamil, English, and Tanglish prompt instructions.
- [ ] Shared tool calls routing through backend Level A / Level B execution policy.

### Stage F: Background Automation & Event Workflows
- [ ] Celery + Redis automated tasks (daily attendance exception digest, CRM follow-up reminders, overdue project alerts).
- [ ] Idempotency keys & bounded retries.

### Stage G: Future Module Integration
- [ ] Architectural placeholders for Finance, Sales, Operations, and Customer Support agents ready for Phase 4 and 5.
