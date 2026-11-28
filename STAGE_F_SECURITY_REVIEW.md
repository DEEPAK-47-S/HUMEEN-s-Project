# HUMEEN OS — Stage F: Security & Governance Review

- **System**: HUMEEN OS Unified ERP & OpenAI Multi-Agent Platform
- **Stage**: F — Autonomous Company Operations
- **Date**: 2026-11-28
- **Auditor**: Antigravity Technical Governance

---

## 1. Security Invariants Verified

| Invariant | Implementation Mechanism | Verification Result |
| :--- | :--- | :--- |
| **No Raw SQL Execution** | Workflow engine dispatches strictly through `TOOL_REGISTRY` functions (`execute_tool`). Direct database text queries are blocked. | **VERIFIED** |
| **Tenant & Company Isolation** | All definitions, runs, steps, and scheduled jobs require and enforce `company_id`. Cross-company operations raise `AIPermissionDeniedException`. | **VERIFIED** |
| **Branch Boundary Access** | Workflow step execution contexts inherit the caller's branch scope. Non-founder branch hopping is blocked by `AIGuardrails.validate_branch_access`. | **VERIFIED** |
| **Level B Approval Enforcement** | Level B tools within workflows cannot execute automatically. They generate an `AIApproval` record and pause the run (`WAITING_APPROVAL`). | **VERIFIED** |
| **No Self-Approval** | The existing `ApprovalService.action_approval` self-approval guard (`requesting_user_id != reviewer_id`) applies to all workflow-originated approvals. | **VERIFIED** |
| **Idempotency Protection** | Run creation and step execution check unique keys to prevent duplicate operations on network retry. | **VERIFIED** |
| **Bounded Retry Policy** | Steps support bounded retry counters (`max_attempts <= 4`) with exponential backoff to prevent denial-of-service loops. | **VERIFIED** |
| **Founder RBAC Protection** | All `/api/v1/ai/workflows*` and `/api/v1/ai/scheduled-jobs*` endpoints require verified Founder or Super Admin JWT roles. | **VERIFIED** |
| **Budget Pre-Flight Checks** | Steps requiring OpenAI invocations pass through `BudgetService.check_budget_or_raise` before provider calls. | **VERIFIED** |
| **Secrets Protection** | Master `OPENAI_API_KEY` remains backend-only. Ephemeral secrets use 600s TTL. DB connection passwords redacted in logs. | **VERIFIED** |
