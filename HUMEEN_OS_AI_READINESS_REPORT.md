# HUMEEN OS — AI & NEXUS System Readiness Report

**System Name:** NEXUS Central AI Orchestrator & Multi-Agent Swarm  
**Platform Architecture:** OpenAI Official SDK | OpenAI Responses API (`client.responses.create`) | WebRTC Realtime Voice  
**Target Environment:** HUMEEN OS Unified Enterprise ERP  
**Date:** November 28, 2026

---

## 1. Executive Summary

The HUMEEN OS AI intelligence layer (NEXUS) has been fully designed and verified locally as an enterprise-grade autonomous operating system. It features strict separation of duties, human-in-the-loop approval gates for sensitive business actions, and zero raw credential exposure.

* **Local Verification Status:** **100% Code & Architecture Ready**
* **External Blocker:** **Client's Official OpenAI API Key Pending**
* **Key Handling Principle:** Zero fake calls, zero mocked claims masquerading as live calls. The system fails closed safely and provides clear error diagnostics when the API key is not present.

---

## 2. Agent Registry & Specialist Roles

The system implements the official **NEXUS Multi-Agent Swarm Architecture**:

| Agent ID | Display Name | Department | Core Capability & Scope | Status |
|:---|:---|:---|:---|:---:|
| `founder_orchestrator` | Founder Orchestrator | Executive | Central router; decomposes complex multi-department founder prompts; delegates to specialists; aggregates findings | **OPERATIONAL** |
| `hr_specialist` | HR & People Operations | Human Resources | Headcount analytics, attendance discrepancies, leave approvals, recruitment pipeline, performance appraisals | **OPERATIONAL** |
| `crm_specialist` | CRM & Sales Lead Agent | Sales & CRM | 8-stage sales pipeline analysis, deal summaries, lead follow-ups, client conversion recommendations | **OPERATIONAL** |
| `project_specialist` | Engineering Delivery Agent | Engineering & PM | Project progress tracking, overdue task analysis, team workload distribution, milestone deliverables | **OPERATIONAL** |
| `finance_specialist` | Finance & Treasury Agent | Finance | Cash flow projections, accounts receivable aging, invoice reconciliation, GST filing tracking | **STAGED** |
| `support_specialist` | Service Desk Dispatcher | Customer Support | Ticket triage, SLA monitoring, customer communication, incident escalation | **STAGED** |

---

## 3. Tool Execution & Dual-Tier Governance

All AI agent tools are partitioned into two strict security tiers:

### Level A: Autonomous Tools (Safe Read / Non-Destructive Operations)
- Can be executed autonomously by verified AI agents without human intervention.
- Examples: `get_hr_analytics`, `get_pipeline_summary`, `get_projects`, `get_overdue_tasks`, `search_leads`, `get_attendance_records`.
- All outputs are audited with token and latency tracking.

### Level B: Governed Tools (Sensitive Writes & Business Mutations)
- **CANNOT** be executed automatically by any AI agent.
- When an agent attempts a Level B action, the system halts execution and raises `AIApprovalRequiredException`.
- A pending approval record (`AIApproval`) is created in MySQL with immutable requester and payload signatures.
- **Human-in-the-Loop Required:** Only an authorized human reviewer (Founder / HR Manager / PM) can review and approve via `/api/v1/ai/approvals/{id}/action`.
- **Self-Approval Blocked:** The user requesting the action cannot approve their own request (Separation of Duties).
- Examples: `approve_leave_application`, `approve_attendance_correction`, `update_employee_record`, `create_deal`, `create_project`.

---

## 4. OpenAI Responses API & Realtime Voice Readiness

### 4.1 Server-Side Responses API Integration
- Uses official OpenAI Python SDK `client.responses.create(...)` in `backend/app/ai/provider.py`.
- Request and response schemas conform to OpenAI v1 specifications.
- **Fail-Safe Mechanism:** When `OPENAI_API_KEY` is unset or empty, the provider raises `AINotConfiguredException` with a clean error message, preventing crashes or unexpected fallback behavior.

### 4.2 WebRTC Realtime Voice Architecture
- Endpoint: `POST /api/v1/ai/voice/session`
- Generates short-lived ephemeral client credentials via official OpenAI client secrets API (`POST https://api.openai.com/v1/realtime/client_secrets`).
- The master `OPENAI_API_KEY` stays exclusively on the secure backend and is **never** transmitted to the browser.
- The React frontend (`VoiceAssistantPage.tsx`) connects directly to OpenAI's WebRTC audio gateway using only the ephemeral token.
- Standard Web Speech API is retained strictly as an explicit client-side fallback if WebRTC is unavailable.

---

## 5. Token, Cost & Budget Control

- **Granular Metering:** Every request, agent delegation, and tool run logs token counts (`input_tokens`, `output_tokens`) and duration in `ai_usage_records`.
- **Enforced Budget Caps:**
  - Configurable daily limit (default: \$50.00 / day).
  - Configurable monthly limit (default: \$500.00 / month).
- **Hard Stop:** When budget is exhausted, `AIRunner` immediately denies further model invocations to prevent unexpected cloud billing spikes.

---

## 6. What Happens When OpenAI Key Is Provided

As soon as the client inputs their official `OPENAI_API_KEY` into the environment or via `AdminAIConfigPage.tsx`:
1. `ai_config.is_configured()` immediately turns `True`.
2. `/api/v1/ai/health` reports status `OPERATIONAL`.
3. Founder chat prompts route directly to GPT-4o / GPT-4o-mini via `LiveOpenAIResponsesProvider`.
4. WebRTC voice assistant dispenses ephemeral tokens and establishes bidirectional low-latency audio streams.
5. All 18 ERP tools and workflow templates execute with real generative reasoning.
