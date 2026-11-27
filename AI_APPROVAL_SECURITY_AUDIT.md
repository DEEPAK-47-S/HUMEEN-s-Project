# HUMEEN OS — AI Approval Lifecycle & Security Audit (Post-Stage C Remediation)

**Updated:** 2026-11-27  
**Audited Files:** `backend/app/ai/services/approval_service.py`, `backend/app/ai/services/execution_service.py`, `backend/app/ai/services/conversation_service.py`, `backend/app/ai/runner.py`, `backend/app/ai/guardrails.py`, `backend/app/ai/policies.py`, `backend/app/ai/tools/__init__.py`, `backend/app/api/v1/ai.py`

---

## 1. Level B Approval Lifecycle Verification

| Lifecycle Requirement | Status | Technical Implementation & Test Evidence |
| :--- | :--- | :--- |
| Model requests restricted `LEVEL_B` tool | **Verified** | `AIRunner._run_agent_execution()` checks `ToolPolicy.get_level(tc.name) == ExecutionLevel.LEVEL_B` before execution; `execute_tool()` also rejects unapproved `LEVEL_B` calls via `AIApprovalRequiredException` unless `context.allow_approved_level_b=True`. |
| Unimplemented `LEVEL_B` tools rejected cleanly | **Verified** | Tools outside `APPROVED_LEVEL_B_EXECUTORS` (e.g., `publish_payroll`, `update_employee_salary`) return explicit `NOT_IMPLEMENTED` errors without queuing or mutating ERP state. |
| Pending action persisted in `ai_approvals` | **Verified** | `ApprovalService.create_approval_request()` stores `tool_name`, `args`, `branch_scope` inside `payload_json`, sets `status="PENDING"`, records `AuditLog`, and sets parent `AIAgentExecution.status="WAITING_APPROVAL"`. |
| Founder-only review & strict decision validation | **Verified** | `GET /api/v1/ai/approvals` and `POST /api/v1/ai/approvals/{id}/action` require `FOUNDER_ROLES`; service verifies active reviewer `FOUNDER_ROLES` and restricts `payload.status` to `{"APPROVED", "REJECTED"}` (`400` otherwise). |
| Self-approval blocked in code | **Verified** | `ApprovalService.action_approval()` enforces `app.requesting_user_id != reviewer_id` (`HTTP 403 Self-approval violation`). |
| Requester branch isolation preserved post-approval | **Verified** | `ApprovalService.action_approval()` reconstructs `AIExecutionContext(is_founder=requester_is_founder, branch_scope=None if requester_is_founder else branch_scope, user_roles=requester_roles or reviewer_roles, allow_approved_level_b=True)` so a Chennai HR Manager cannot cause a Coimbatore mutation upon Founder approval (`FAILED` with `Cross-branch access violation`). |
| State machine (`PENDING -> APPROVED -> EXECUTING -> EXECUTED \| FAILED`, `REJECTED`, `EXPIRED`) | **Verified** | Row locked via `with_for_update()`. Valid approvals execute allowlisted ERP service via `execute_tool()`, store JSON output in `AIApproval.execution_result` (exposed on `ApprovalResponse`), log `AIToolExecution(execution_policy="LEVEL_B_APPROVED")`, transition parent execution to `COMPLETED` (or `REJECTED` on rejection), and block duplicate submissions (`400`). |
| Celery expiry job | **Verified (Unit Call)** | `app.tasks.worker.expire_stale_ai_approvals()` marks overdue `PENDING` rows `EXPIRED`. |

---

## 2. Security & Authorization Remediation Matrix

| Finding ID | Prior Issue | Post-Remediation Status | Verification Result |
| :--- | :--- | :--- | :--- |
| **SEC-01** | `POST /api/v1/ai/chat` allowed any logged-in `Employee` or `Client` to query specialists | **RESOLVED** | `api/v1/ai.py` enforces `AgentRolePolicy.is_role_authorized(payload.agent_id, roles)`. `Employee` & `Client` receive `403` on all 4 agents; `HR Manager`, `Sales Manager`, and `Project Manager` can access only their own domain agent within assigned `branch_id`. |
| **SEC-02** | `ExecutionService.list_executions()`, `ConversationService`, and `ApprovalService.action_approval()` lacked `company_id` isolation | **RESOLVED** | `ExecutionService.list_executions()` joins `AIConversation.company_id == company_id`; `ConversationService` and `ApprovalService.action_approval(..., company_id=comp_id)` enforce tenant match (`404` across companies). |
| **SEC-03** | Naive regex (`\bselect\b.*\bfrom\b`, `\bexec\b`) caused false positives on normal English | **RESOLVED** | Replaced with structural injection signatures in `AIGuardrails.FORBIDDEN_INJECTION_PATTERNS` (`DROP TABLE`, `UNION SELECT`, stacked `; DROP`, `xp_cmdshell`, `os.system`, `subprocess.*`). Confirmed *"Please select the top leads from Chennai branch"* succeeds (`200`) while SQL/shell injection returns `403`. |
| **SEC-04** | Broad `Exception -> 400` masking in `/chat` & missing approval status check | **RESOLVED** | `AIException.status_code` maps accurately (`429` rate-limit/budget, `504` timeout, `502` upstream provider, `503` disabled/not ready, `403` permission denied, `500` unexpected internal bug). |
| **SEC-05** | Demo passwords compiled into production frontend bundle | **RESOLVED** | `frontend/src/pages/LoginPage.tsx` Quick Test Credentials gated with `{import.meta.env.DEV && (...)}`. Production bundle scan confirms `founder12345=False`, `humeen12345=False`. |
