# IMPLEMENTATION_PLAN_STAGE_D.md

## 📚 Overview
This document defines the implementation plan for **Stage D – Founder AI Command Center** of the HUMEEN OS project. The plan is based on a **real inspection of the current codebase** – both frontend and backend – to avoid assuming the existence of endpoints or UI components that are not present.

---

## 1️⃣ Existing Codebase Snapshot (as of 2026‑11‑27)

### 1.1 Front‑end (React + TypeScript + Vite + Tailwind)
| Folder | Notable files | Purpose |
|--------|---------------|---------|
| `src/App.tsx` | Root app component | Sets up router and layout. |
| `src/components/layout/Navbar.tsx` | Navigation bar (top) |
| `src/components/layout/Sidebar.tsx` | Sidebar with navigation links (currently used by existing pages). |
| `src/pages/DashboardPage.tsx` | Dashboard for employees/HR/CRM etc. (already implemented for Phase 1‑3). |
| `src/pages/EmployeesPage.tsx` | Employee list (HR). |
| `src/pages/AttendancePage.tsx` | Attendance punch‑in/out UI. |
| `src/pages/CrmPage.tsx` | CRM leads & pipeline UI. |
| `src/pages/ProjectsPage.tsx` & `ProjectDetailPage.tsx` | Project list & detail, Gantt, tasks. |
| `src/pages/WorkReportsPage.tsx` | Daily work‑report UI. |
| `src/pages/RecruitmentPage.tsx`, `LeavesPage.tsx`, `PerformancePage.tsx` | HR modules already present. |
| `src/services/api.ts` | Generic HTTP wrapper (axios). |
| `src/services/aiApi.ts` | **AI‑related client** – contains functions that call the backend AI endpoints (see below). |
| `src/types/ai.ts` | Types for AI requests/responses. |
| `src/stores/authStore.ts` | Authentication / token handling (JWT). |

### 1.2 Backend (FastAPI)
All routes live under `backend/app/api/v1/`. The following AI‑related routes were discovered (via grep for `@router`):

| Method | Path | Handler | Description |
|--------|------|---------|-------------|
| **GET** | `/api/v1/ai/health` | `get_ai_health` | Returns AI configuration readiness (no credentials). |
| **GET** | `/api/v1/ai/agents` | `list_registered_agents` | Returns list of agents from the registry, requires Founder role. |
| **GET** | `/api/v1/ai/usage` | `get_ai_usage_and_budget` | Token usage, model usage, budget status. |
| **GET** | `/api/v1/ai/conversations` | `list_conversations` | Paginated list of AI conversations. |
| **POST**| `/api/v1/ai/conversations` | `create_conversation` | Starts a new conversation. |
| **GET** | `/api/v1/ai/conversations/{conversation_id}` | `get_conversation_details` |
| **GET** | `/api/v1/ai/conversations/{conversation_id}/messages` | `get_conversation_messages` |
| **GET** | `/api/v1/ai/executions` | `list_executions` | Lists AI executions, optional `agent_id` filter. |
| **GET** | `/api/v1/ai/approvals` | `list_pending_approvals` | Returns pending approvals (requires Founder). |
| **POST**| `/api/v1/ai/approvals/{approval_id}/action` | `action_approval` | Approve / reject an approval (Founder only). |
| **POST**| `/api/v1/ai/chat` | `execute_agent_chat` | Main chat endpoint – receives `AIChatRequest` and returns `AIChatResponse`. |
| **GET**| `/api/v1/attendance/...` , `/api/v1/crm/...` , `/api/v1/projects/...` etc. – existing non‑AI business APIs (used by current Phase 1‑3 pages). |

**Missing / Not Yet Implemented End‑points** (required for the Founder Command Center):
- **System health page** needs checks for MySQL, Redis, Celery, OpenAI key. No dedicated route currently returns those statuses – only `/api/v1/ai/health` (AI‑only). We will need a **backend health endpoint** (e.g., `/api/v1/health`) or reuse existing health checks if they exist elsewhere (search did not reveal one). This will be a **dependency** for Stage D.
- **Voice assistant realtime endpoint** – none exists. The UI will be a placeholder with a “Not configured” badge.

### 1.3 Existing Authentication / RBAC
- JWT authentication is handled in `backend/app/api/v1/auth.py` (login/refresh).
- `require_roles` dependency is used in AI routes to restrict to Founder (and sometimes Super Admin). The UI must guard pages using the same role check (frontend reads the user’s role from the auth token).

---

## 2️⃣ Milestones & Implementation Tasks
The following milestones follow the structure you requested. Each milestone lists **files to create/modify**, **existing components to reuse**, **backend endpoints needed**, **dependencies**, **tasks**, **acceptance criteria**, and **tests**.

### Milestone 1 – Founder Dashboard & Navigation Shell
**Status:** **COMPLETED & VERIFIED (2026-11-27)**
**Goal:** Provide a clean sidebar layout and a new top‑level route `/founder` that shows a dashboard with real metrics.

| Aspect | Details |
|--------|---------|
| **Files created** | `src/pages/founder/FounderCommandCenterPage.tsx`, `src/components/auth/FounderGuard.tsx`.
| **Files modified** | `src/App.tsx`, `src/components/layout/Sidebar.tsx`, `src/services/aiApi.ts`, `src/types/ai.ts`.
| **Backend endpoints connected** | `GET /api/v1/dashboard/overview`, `GET /api/v1/crm/reports/summary`, `GET /api/v1/projects`, `GET /api/v1/ai/agents`, `GET /api/v1/ai/usage`, `GET /api/v1/ai/executions`, `GET /api/v1/ai/approvals`, `GET /api/v1/ai/health`.
| **Acceptance & Tests** | TypeScript check (`tsc`) passed, production Vite build passed (`dist/assets/index-DXE_QUEi.js`), zero secrets in bundle, 14 backend integration tests passed (`51.90s`).
---

### Milestone 2 – AI Agent Management Center
**Status:** **COMPLETED & VERIFIED (2026-11-27)**
**Goal:** Display a table and card grid of registered agents with genuine operational statuses and tool capabilities.

| Aspect | Details |
|--------|---------|
| **Files created** | `src/pages/founder/AgentManagementPage.tsx`.
| **Files modified** | `src/App.tsx` (route `/founder/agents` mounted with `FounderGuard`).
| **Backend endpoints connected** | `GET /api/v1/ai/agents`, `GET /api/v1/ai/health`, `GET /api/v1/ai/executions?agent_id=...`.
| **Features implemented** | 9 agent specifications displayed; genuine status indicators (`Active & Ready`, `Not Configured`, `Roadmap Spec`); expandable tool matrices distinguishing Read, Level A Write, and Level B Approval tools; search and filtering by department and status; per-agent execution statistics.
| **Acceptance & Tests** | TypeScript compile passed (`tsc --noEmit`), Vite production build passed (`0 errors`), 14 backend tests passed.
---

### Milestone 3 – Founder AI Chat Workspace
**Status:** **COMPLETED & VERIFIED (2026-11-27)**
**Goal:** Provide a chat UI that talks to the real `POST /api/v1/ai/chat` endpoint and displays tool‑call progress.

| Aspect | Details |
|--------|---------|
| **Files created** | `src/pages/founder/AIChatPage.tsx`.
| **Files modified** | `src/App.tsx` (route `/founder/chat` mounted with `FounderGuard`).
| **Backend endpoints connected** | `GET /api/v1/ai/conversations`, `POST /api/v1/ai/conversations`, `GET /api/v1/ai/conversations/{id}/messages`, `POST /api/v1/ai/chat`, `POST /api/v1/ai/approvals/{id}/action`, `GET /api/v1/ai/health`.
| **Features implemented** | Multi-session conversation sidebar, specialist selector (Founder Orchestrator, HR, CRM, Project agents), real-time chat execution stream, expandable ERP tool call inspection drawer (arguments, execution latency, results), inline Level B governance approval decision triggers, token telemetry counters, and prompt suggestion starters.
| **Acceptance & Tests** | TypeScript check (`tsc`) passed, production Vite build passed (`dist/assets/index-CvkjjpwE.js`), Vitest suite passed (`7 passed`), 14 backend integration tests passed (`33.24s`).
---

### Milestone 4 – Approval Management Center
**Goal:** List pending approvals and allow Founder to approve/reject.

| Aspect | Details |
|--------|---------|
| **Files to create** | `src/pages/ApprovalCenterPage.tsx`, `src/components/approvals/ApprovalTable.tsx`.
| **Reuse** | Existing table styles from Milestone 2.
| **Backend** | `GET /api/v1/ai/approvals` (exists) – returns pending approvals.
- `POST /api/v1/ai/approvals/{approval_id}/action` (exists) – payload `{decision: "APPROVE"|"REJECT"}`.
| **Tasks** |
1. Add sidebar link *Approvals*.
2. Render a table with columns: ID, Requested action, Requesting agent, Risk level, Department, Created‑at, Expiry, Status button.
3. When the Founder clicks *Approve* or *Reject*, send the POST request and update the row status.
4. Disable the buttons for approvals already decided.
5. Ensure the backend enforces *no self‑approval* – the UI just forwards the request.
| **Acceptance** |
- Pending approvals appear.
- Approve/Reject actions succeed and UI updates without a full reload.
| **Tests** |
- Mock pending approvals list and verify table rendering.
- Mock approval action response and verify row state changes.
---

### Milestone 5 – AI Usage & Cost Monitoring Page
**Goal:** Show real token usage, model breakdown, and cost (if available).

| Aspect | Details |
|--------|---------|
| **Files to create** | `src/pages/AIUsagePage.tsx`, `src/components/usage/UsageChart.tsx`.
| **Reuse** | Existing chart library – the project already uses `recharts` (checked via `package.json`).
| **Backend** | `GET /api/v1/ai/usage` (exists) – response includes `total_input_tokens`, `total_output_tokens`, `model_usage` dict, `budget_status`.
| **Tasks** |
1. Add route `/founder/usage`.
2. Display numeric totals and a bar chart of model usage.
3. If `budget_status.cost_estimated` is `null` or missing, show *“Cost unavailable – pricing data not configured.”*.
| **Acceptance** |
- All numbers match API payload.
- Chart renders correctly.
- Cost unavailable message appears when appropriate.
| **Tests** |
- Mock usage response with/without cost and verify UI.
---

### Milestone 6 – AI Execution Logs Page
**Goal:** List executions with details and drill‑down view.

| Aspect | Details |
|--------|---------|
| **Files to create** | `src/pages/ExecutionLogPage.tsx`, `src/components/executions/ExecutionTable.tsx`, `src/components/executions/ExecutionDetailModal.tsx`.
| **Backend** | `GET /api/v1/ai/executions` (exists). Supports optional `agent_id` filter – we will use it for detailed view.
| **Tasks** |
1. Add sidebar link *Execution Logs*.
2. Render a paginated table (or simple scroll) with columns: Execution ID, Agent, Started, Completed, Status, Tool count.
3. Clicking a row opens a modal showing full request/response JSON, token usage, and any error messages.
| **Acceptance** |
- Executions load and display.
- Modal shows accurate JSON data.
| **Tests** |
- Mock a list of executions and verify table rows.
- Mock execution detail and verify modal content.
---

### Milestone 7 – System Health & Integration Monitoring Page
**Goal:** Show health of backend, DB, MySQL, Redis, Celery, OpenAI configuration.

| Aspect | Details |
|--------|---------|
| **Files to create** | `src/pages/SystemHealthPage.tsx`, `src/components/health/HealthCard.tsx`.
| **Backend** | **Missing**: a unified health endpoint for MySQL/Redis/Celery. The only existing health‑related endpoint is `/api/v1/ai/health` (AI only). Therefore this milestone **depends on a backend addition**:
- Add `GET /api/v1/health` (or `/api/v1/system/health`) that returns JSON with keys: `backend`, `database` (`sqlite`/`mysql` reachable), `redis`, `celery`, `openai` (status: `configured`/`not_configured`).
- The backend can reuse existing health utilities (`uvicorn` health, SQLAlchemy engine check, redis ping, celery inspect). This will be a **backend dependency** noted in the plan.
| **Tasks** |
1. Add a placeholder page that initially shows *“Health endpoint not available – backend work pending.”*.
2. Once the backend endpoint is added, fetch the JSON and render `HealthCard` components with green/red status circles.
| **Acceptance** |
- After backend implementation, all services report correct statuses.
- Missing services show *Not Configured*.
| **Tests** |
- Mock health JSON and verify UI badges.
---

### Milestone 8 – Voice Assistant UI Foundation
**Goal:** Provide a UI shell for voice interaction, but do not claim functional voice.

| Aspect | Details |
|--------|---------|
| **Files to create** | `src/pages/VoiceAssistantPage.tsx`, `src/components/voice/VoiceControl.tsx`.
| **Backend** | No realtime voice endpoint exists. UI will display a mic button that toggles *Listening*/**Idle* state; if a backend endpoint `POST /api/v1/voice/start` is later added, the UI can be wired.
| **Tasks** |
1. Add navigation link *Voice Assistant*.
2. Show a centered mic icon; when clicked, toggle a local state `listening`.
3. Display a label *“Voice integration not configured”* underneath.
| **Acceptance** |
- UI works without errors.
- Clear notice of missing backend.
| **Tests** |
- Verify button toggles state and label persists.
---

### Milestone 9 – Testing, Responsive Design & Documentation
**Goal:** Ensure the whole Command Center works across devices and is covered by tests.

| Tasks |
- Run `npm run build` and fix any TypeScript errors.
- Execute existing frontend unit tests (if any) and add new ones for the pages created.
- Perform manual responsive testing (browser dev tools) for mobile breakpoints.
- Update `PROJECT_STATUS.md` to reflect *Stage D – Implementation in progress* and list any pending backend dependencies.
- Add `AI_IMPLEMENTATION_AUDIT.md` (if not already present) – **do not recreate**; if file exists, just append a section.
- Create `STAGE_D_IMPLEMENTATION_REPORT.md` with a summary of completed milestones, screenshots (link to artifact files), and remaining gaps.
---

## 3️⃣ Backend Dependency Summary
| Dependency | Description | Reason |
|------------|-------------|--------|
| **System health endpoint** (`GET /api/v1/health` or similar) | Returns status of MySQL, Redis, Celery, OpenAI key. | Needed for Milestone 7. |
| **Agent status enrichment** (if `status` field in `AgentRegistryResponse` does not already contain the required categories) | May need to add enum values (`REGISTERED`, `AVAILABLE`, `RUNNING`, `DISABLED`, `ERROR`, `NOT_CONFIGURED`). | Required for accurate status display in Milestone 2. |
| **Optional**: batch execution count per agent (to avoid N+1 calls). Could be added later; initial solution can call `/api/v1/ai/executions?agent_id=` per row. |

## 4️⃣ Acceptance Checklist (overall)
- All nine UI pages are reachable via the sidebar and protected to Founder role.
- No hard‑coded numbers; every metric comes from a live backend API.
- When a required backend endpoint is missing, the UI shows a *“Not configured / pending backend work”* banner.
- Frontend passes TypeScript compile and production build.
- No API keys or secret data are present in the built assets.
- Updated documentation files (`PROJECT_STATUS.md`, `STAGE_D_IMPLEMENTATION_REPORT.md`) are committed.

---

## 📌 Next Steps
1. **Create this implementation plan file** (`IMPLEMENTATION_PLAN_STAGE_D.md`) – already done.
2. **Begin Milestone 1** (Dashboard & navigation shell). After completing the milestone, I will run the frontend build, commit the changes (awaiting your explicit push approval), and present the results.
3. **If any backend dependency is needed**, I will open a separate issue in the repo (or request you to add the endpoint) before proceeding with the related milestone.

*Please confirm that the plan looks good, and give the go‑ahead to start Milestone 1.* 🚀
