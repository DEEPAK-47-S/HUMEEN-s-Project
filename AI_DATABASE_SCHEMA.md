# HUMEEN OS — AI Database Schema Specification (Stage B)

Database Revision: `807fb55feeb5_stage_b_ai_foundation.py`

---

## 1. Tables Overview

### 1. `ai_conversations`
Represents an ongoing interaction thread between the Founder and the AI platform.
- `id` (VARCHAR(36), PK): UUID.
- `company_id` (VARCHAR(36), FK $\rightarrow$ `companies.id`): Tenant scope.
- `branch_id` (VARCHAR(36), FK $\rightarrow$ `branches.id`, Nullable): Assigned branch scope.
- `user_id` (VARCHAR(36), FK $\rightarrow$ `users.id`): Conversation owner.
- `title` (VARCHAR(200)): Conversation title.
- `status` (VARCHAR(30)): `Active`, `Archived`, `Closed`.
- `agent_id` (VARCHAR(50)): Initial specialist/orchestrator ID.
- `total_messages` (INT): Message count.
- `total_tokens` (INT): Token count.
- `estimated_cost` (NUMERIC(10,4)): Cost in USD.
- `created_at`, `updated_at` (DATETIME): UTC timestamps.
- Index: `ix_ai_conversations_user_created` (`user_id`, `created_at`).

### 2. `ai_messages`
Individual message turn within a conversation.
- `id` (VARCHAR(36), PK): UUID.
- `conversation_id` (VARCHAR(36), FK $\rightarrow$ `ai_conversations.id`): Parent thread.
- `user_id` (VARCHAR(36), FK $\rightarrow$ `users.id`, Nullable): Author user if applicable.
- `role` (VARCHAR(20)): `system`, `user`, `assistant`, `tool`.
- `content` (TEXT): Message payload.
- `agent_id` (VARCHAR(50), Nullable): Specialist agent identity.
- `tool_calls_json` (TEXT, Nullable): Structured tool call invocations.
- `tool_call_id` (VARCHAR(100), Nullable): Correlated tool call ID.
- `model` (VARCHAR(50), Nullable): LLM model used.
- `tokens_input`, `tokens_output` (INT).
- `created_at` (DATETIME).
- Index: `ix_ai_messages_conv_created` (`conversation_id`, `created_at`).

### 3. `ai_agent_executions`
Granular lifecycle record of an agent processing an instruction.
- `id` (VARCHAR(36), PK): UUID.
- `conversation_id` (VARCHAR(36), FK $\rightarrow$ `ai_conversations.id`, Nullable).
- `user_id` (VARCHAR(36), FK $\rightarrow$ `users.id`, Nullable).
- `agent_id` (VARCHAR(50)): Assigned agent ID.
- `parent_execution_id` (VARCHAR(36), Nullable): For handoffs.
- `status` (VARCHAR(30)): `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`, `CANCELLED`, `WAITING_APPROVAL`.
- `instruction` (TEXT), `output` (TEXT), `error_message` (TEXT).
- `turns_count`, `tool_calls_count`, `tokens_input`, `tokens_output`, `duration_ms` (INT).
- `estimated_cost` (NUMERIC(10,4)).
- `started_at`, `completed_at` (DATETIME).

### 4. `ai_tool_executions`
Audit log of individual backend business service calls executed by an agent.
- `id` (VARCHAR(36), PK): UUID.
- `execution_id` (VARCHAR(36), FK $\rightarrow$ `ai_agent_executions.id`).
- `agent_id` (VARCHAR(50)), `tool_name` (VARCHAR(100)).
- `input_args_json` (TEXT), `output_result_json` (TEXT), `error` (TEXT).
- `status` (VARCHAR(30)): `SUCCESS`, `FAILED`, `PERMISSION_DENIED`, `BLOCKED`.
- `execution_policy` (VARCHAR(20)): `LEVEL_A`, `LEVEL_B`.
- `duration_ms` (INT), `created_at` (DATETIME).

### 5. `ai_usage_records`
Cost and token ledger.
- `id` (VARCHAR(36), PK): UUID.
- `company_id`, `user_id`, `agent_id`, `model`, `endpoint`.
- `tokens_input`, `tokens_output`, `tokens_total` (INT).
- `estimated_cost` (NUMERIC(10,4)).
- `request_success` (BOOLEAN), `error_type` (VARCHAR(50)).
- `created_at` (DATETIME, Indexed).

### 6. `ai_approvals`
Human-in-the-loop pending approval tray for Level B actions.
- `id` (VARCHAR(36), PK): UUID.
- `company_id`, `execution_id`, `requesting_agent_id`, `requesting_user_id`.
- `action_type` (VARCHAR(100)), `action_description` (TEXT), `payload_json` (TEXT).
- `risk_level` (VARCHAR(20)): `MEDIUM`, `HIGH`, `CRITICAL`.
- `status` (VARCHAR(30)): `PENDING`, `APPROVED`, `REJECTED`, `EXPIRED`, `EXECUTED`, `FAILED`.
- `expires_at`, `reviewed_at` (DATETIME).
- `reviewed_by` (VARCHAR(36), FK $\rightarrow$ `users.id`, Nullable).
- `review_comments` (TEXT), `execution_result` (TEXT).

### 7. `ai_agent_events`
Tracing and handoff event stream.
- `id` (VARCHAR(36), PK): UUID.
- `execution_id` (VARCHAR(36), FK $\rightarrow$ `ai_agent_executions.id`).
- `event_type` (VARCHAR(50)): `TURN_START`, `TOOL_CALL`, `HANDOFF`, `GUARDRAIL_CHECK`, `ERROR`, `TURN_COMPLETE`.
- `agent_id` (VARCHAR(50)), `details_json` (TEXT), `created_at` (DATETIME).
