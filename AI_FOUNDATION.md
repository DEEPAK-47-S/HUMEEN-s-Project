# HUMEEN OS — AI Foundation Architecture (Stage B)

## 1. Overview
Stage B establishes the foundational layer for OpenAI integration in HUMEEN OS. It enables:
- Authenticated, server-side-only AI execution architecture.
- Full persistence of multi-agent conversations, message turns, tool calls, and human approvals.
- Budget cap enforcement preventing runaway API usage.
- Strict agent readiness semantics (`module_status` vs `agent_status`) guaranteeing no fake active agents are reported.

---

## 2. Package Architecture (`backend/app/ai`)

```
backend/app/ai/
├── __init__.py           # Exports ai_config and agent_registry
├── config.py             # Server-side configuration, models, budget limits
├── registry.py           # Central agent registry maintaining metadata & tool allowlists
├── context.py            # Strongly-typed AIExecutionContext (user, company, branch_scope, db)
├── policies.py           # ExecutionLevel (LEVEL_A, LEVEL_B, LEVEL_C) and tool classification
├── guardrails.py         # Anti-SQL-injection, cross-branch isolation gates
├── exceptions.py         # Specialized AI exceptions (BudgetExceeded, NotConfigured, etc.)
├── schemas/
│   ├── agent.py          # ModuleStatus, AgentStatus, AgentMetadata, AgentRegistryResponse
│   ├── conversation.py   # ConversationCreate, ConversationResponse, MessageCreate, MessageResponse
│   ├── execution.py      # ExecutionResponse, ToolExecutionResponse
│   ├── usage.py          # UsageRecordResponse, BudgetStatusResponse
│   └── approval.py       # ApprovalCreate, ApprovalAction, ApprovalResponse
└── services/
    ├── conversation_service.py # Thread lifecycle, message appending, ownership checks
    ├── budget_service.py       # Daily & monthly spend aggregation and limit enforcement
    ├── usage_service.py        # Token counting and model cost estimation
    ├── execution_service.py    # Pre-execution checks (config, budget, registry status)
    └── approval_service.py     # Level B action creation, pending queue, review lifecycle
```

---

## 3. Security Principles Enforced
1. **No Client-Side Secrets**: Browser never receives API keys.
2. **Founder-Only Gating**: All AI routes are guarded by `require_roles(["Founder", "Super Admin"])`.
3. **No Direct Model Database Access**: Models interact solely via structured Python tool functions.
4. **No Self-Approval**: Agents cannot approve their own actions; Level B requests require explicit authenticated human review.
