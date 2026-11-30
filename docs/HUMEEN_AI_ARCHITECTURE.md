# HUMEEN OS — Production AI Architecture Specification

**Version:** 1.0  
**Date:** 2026-11-29  
**Core Framework:** OpenAI Responses API, Specialist Agent Routing, and Level-Based Execution Governance

---

## 1. Architectural Philosophy

HUMEEN OS AI does not function as an isolated chatbot or an unrestricted natural language database querier. It operates as an **authenticated enterprise co-pilot** integrated into the core ERP application layer:

```
[ Authenticated User Request ]
             │
             ▼
[ FastAPI Auth Middleware ] ──► Extracts User ID, Company ID, Branch ID & RBAC Roles
             │
             ▼
[ AI Execution Context ] ────► Injects immutable human principal context
             │
             ▼
[ NEXUS / Founder Orchestrator ] ──► Evaluates intent & routes to Specialist Agent
             │
             ├──► HR Specialist Agent (hr_specialist)
             ├──► CRM Specialist Agent (crm_specialist)
             ├──► Project Specialist Agent (project_specialist)
             │
             ▼
[ Permission-Checked Tool Registry ] ──► Validates role authorization for invoked tool
             │
             ▼
[ Execution Level Policy ]
   ├── Level A (Read / Low-Risk Writes) ──► Executes domain service in DB transaction
   │                                        Writes audit log & returns structured card
   │
   └── Level B (Sensitive Mutations)   ──► HALTS EXECUTION.
                                            Generates cryptographic approval request
                                            Awaits authorized second-human approval
```

---

## 2. Agent Specialists & Registry

1. **Founder Orchestrator (`founder_orchestrator`):**
   - **Allowed Roles:** `Founder`, `Super Admin`
   - **Responsibility:** High-level executive synthesis, cross-department queries, and dispatching tasks to specialist subagents (`dispatch_hr_agent`, `dispatch_crm_agent`, `dispatch_project_agent`).
2. **HR Specialist Agent (`hr_specialist`):**
   - **Allowed Roles:** `Founder`, `Super Admin`, `HR Manager`, `Branch Manager`
   - **Responsibility:** Employee lifecycle analytics, attendance summaries, leave applications, recruitment pipeline review, and performance appraisals.
3. **CRM Specialist Agent (`crm_specialist`):**
   - **Allowed Roles:** `Founder`, `Super Admin`, `Sales Manager`, `Sales Executive`, `Branch Manager`
   - **Responsibility:** Lead funnel analysis, deal value summaries, lead creation, stage transitions, and client profile queries.
4. **Project Specialist Agent (`project_specialist`):**
   - **Allowed Roles:** `Founder`, `Super Admin`, `Project Manager`, `Team Lead`, `Branch Manager`
   - **Responsibility:** Milestone progress, task creation, workload distribution, and daily work report synthesis.

---

## 3. Human-in-the-Loop Approval Governance (Level B)

Sensitive business actions cannot be executed directly by AI models. They require explicit human review:

- **Self-Approval Prevention:** The user who prompted the AI cannot approve the resulting request.
- **Role Re-validation:** Only authorized human users with the required operational role can review and approve.
- **Payload Immutability:** Approvals contain a cryptographic SHA-256 hash of the target mutation payload. If the payload is tampered with or replayed, execution is rejected.
- **Audit Logging:** Every approval generates a permanent entry in `ai_approvals` and `audit_logs` recording the requester, reviewer, timestamp, and transaction outcome.

---

## 4. OpenAI Realtime Voice Integration

- **Security Path:** WebRTC voice connections use ephemeral tokens generated via `POST /api/v1/ai/voice/session`.
- **Key Isolation:** The master OpenAI API key is never sent to the client browser or exposed in frontend JavaScript bundles.
- **Identical Security Enforcement:** Voice tools route through the exact same backend dispatcher, RBAC permissions, and Level B approval gates as text chat.
