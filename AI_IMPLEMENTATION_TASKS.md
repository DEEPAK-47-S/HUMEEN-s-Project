# HUMEEN OS — AI Implementation Master Task Tracker

| Task ID | Stage | Description | Ownership | Status |
| :--- | :--- | :--- | :--- | :--- |
| **ST-A01** | Stage A | Audit existing backend routers, models, services & frontend build | Security & Arch | **Done** |
| **ST-A02** | Stage A | Sanitize public credentials from `README.md` & add production guard to `seed.py` | Security & Arch | **Done** |
| **ST-A03** | Stage A | Document SQLite vs MySQL 8.4 and Docker host environment realities | Database & DevOps | **Done** |
| **ST-A04** | Stage A | Generate `AI_IMPLEMENTATION_AUDIT.md` and `AI_SECURITY_REVIEW.md` | Security & Arch | **Done** |
| **ST-A05** | Stage A | Generate `AI_IMPLEMENTATION_PLAN.md` and `AI_IMPLEMENTATION_TASKS.md` | Lead AI Arch | **Done** |
| **ST-B01** | Stage B | Define AI SQLAlchemy models (`AIConversation`, `AIMessage`, `AIToolExecution`, `AIApproval`, `AIUsageRecord`) | Backend Data | Pending |
| **ST-B02** | Stage B | Generate Alembic migration for AI tables and apply schema update | Backend Data | Pending |
| **ST-B03** | Stage B | Implement `AIConfig`, model ID constants, rate limits, and budget calculation | AI Core | Pending |
| **ST-B04** | Stage B | Implement Agent Registry with `ACTIVE`, `NOT_READY`, `DISABLED` statuses | AI Core | Pending |
| **ST-B05** | Stage B | Implement Tool Execution Layer with Level A / Level B policy gating | AI Core | Pending |
| **ST-B06** | Stage B | Implement Token Usage and Cost Estimation tracker | AI Core | Pending |
| **ST-C01** | Stage C | Implement HR Specialist Agent & tools (attendance, leaves, headcount, recruitment) | AI Specialist | Pending |
| **ST-C02** | Stage C | Implement CRM Specialist Agent & tools (leads, pipeline, deals, clients) | AI Specialist | Pending |
| **ST-C03** | Stage C | Implement Project Specialist Agent & tools (projects, tasks, DWR, milestones) | AI Specialist | Pending |
| **ST-C04** | Stage C | Implement Founder Orchestrator (intent routing, handoffs, report aggregation) | AI Orchestration | Pending |
| **ST-C05** | Stage C | Register future agents (Finance, Operations, Support) as `NOT_READY` | AI Core | Pending |
| **ST-D01** | Stage D | Create FastAPI AI endpoints (`/api/v1/ai/chat`, `/api/v1/ai/approvals`, `/api/v1/ai/usage`, `/api/v1/ai/agents`) | Backend API | Pending |
| **ST-D02** | Stage D | Build Founder AI Command Center React page (`/founder/ai-command-center`) | Frontend UI | Pending |
| **ST-D03** | Stage D | Implement real-time agent handoff and tool execution visualizer | Frontend UI | Pending |
| **ST-D04** | Stage D | Implement Level B Approval Tray with Approve/Reject actions | Frontend UI | Pending |
| **ST-E01** | Stage E | Implement Ephemeral WebRTC session token endpoint | Backend Realtime | Pending |
| **ST-E02** | Stage E | Implement React WebRTC Voice Assistant with Tamil/English/Tanglish system prompts | Frontend Voice | Pending |
| **ST-E03** | Stage E | Connect Voice Assistant to unified business tools layer | Voice Integration | Pending |
| **ST-F01** | Stage F | Wire Celery & Redis background scheduled tasks (daily HR/CRM/Project digests) | Automation | Pending |
| **ST-F02** | Stage F | Implement bounded retry policy and idempotency guards | Automation | Pending |
| **ST-T01** | Stage G | Verification test suite: Mocked OpenAI agent tests, tool permission tests, approval tests | Testing & QA | Pending |
| **ST-T02** | Stage G | Full end-to-end regression across Phase 1, 2, 3 and frontend build verification | Testing & QA | Pending |
