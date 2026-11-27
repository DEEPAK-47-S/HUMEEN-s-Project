# HUMEEN OS — AI Multi-Agent Security & Governance Policy

**Version**: 1.0.0  
**Target Architecture**: OpenAI Python Agents SDK + Realtime API (WebRTC)  
**Security Classification**: Enterprise Tier-1

---

## 1. Core Security Tenets

1. **Strict Server-Side Key Isolation**:
   - The permanent `OPENAI_API_KEY` is **never** shared with or exposed to the React frontend, mobile clients, logs, or local storage.
   - All text agent turns and multi-agent handoffs run strictly within authenticated FastAPI backend services.
2. **Short-Lived Ephemeral WebRTC Credentials for Voice**:
   - When the Founder initiates a voice session, the backend authenticates the user, verifies Founder RBAC, and issues an ephemeral, short-lived session token (or mediates the WebRTC peer connection).
   - Voice agent tool calls are routed back through the backend's secure tool execution layer.
3. **Zero Raw SQL or Arbitrary Execution**:
   - Agents **never** receive raw SQL query tools, shell execution tools, filesystem tools, or unrestricted outbound network tools.
   - All tool calls must invoke strongly-typed, schema-validated Python business service functions (`HRMSService`, `CRMService`, `ProjectService`).
4. **Independent RBAC & Branch Scope Enforcement**:
   - The model's reasoning or instructions are treated as **untrusted**.
   - Even if the model asks to view Coimbatore records, the backend verifies `current_user.branch_id` and role permissions before returning data.
   - Founder has universal switcher privilege; staff agents are strictly locked to their assigned branch.
5. **No Self-Approval**:
   - An agent cannot approve its own requested actions. Level B actions are persisted in `AIApproval` table and require explicit human authentication.

---

## 2. Autonomy & Execution Levels

```mermaid
flowchart TD
    UserReq["Founder Instruction (Text / Voice)"] --> Orchestrator["Founder Orchestrator (Agents SDK)"]
    Orchestrator --> PolicyGate{"Execution Policy Gate"}
    
    PolicyGate -->|"Level A (Low Risk, Read-only)"| ExecA["Automatic Execution via Service Tools"]
    PolicyGate -->|"Level B (High Risk / Irreversible)"| CreateApp["Create AIApproval Record (Status: Pending)"]
    PolicyGate -->|"Level C (Forbidden / Dangerous)"| BlockAction["Blocked & Audited with Reason"]
    
    CreateApp --> UI["Founder UI / Realtime Prompt: Review & Approve"]
    UI -->|"Founder Approves"| ExecB["Execute via Backend Service + Audit Log"]
    UI -->|"Founder Rejects"| RejectB["Cancel & Audit Reason"]
```

### Level A — Autonomous (Execute & Report)
- Reading headcount, employee lists, probation alerts.
- Analyzing attendance rates, daily late arrivals, shift exceptions.
- Fetching CRM pipeline status, lead details, deal amounts.
- Summarizing project milestones, task statuses, daily work reports.
- Preparing internal draft summaries and analytical recommendations.

### Level B — Human-in-the-Loop (Approval Mandatory)
- Converting candidate to employee (financial compensation & headcount commitment).
- Modifying employee salary or personal records.
- Employee status changes or terminations.
- Approving or rejecting leave applications on behalf of management.
- Approving attendance regularization requests.
- Future financial transactions: payroll release, customer invoices, payment authorizations.

### Level C — Forbidden (Strictly Blocked)
- Any attempt to execute arbitrary SQL or database DDL.
- Attempting to view audit log deletion or tampering.
- Extracting API keys, environment variables, or password hashes.
- Bypassing branch isolation or elevating permissions.

---

## 3. Credentials Sanitization & Audit Report

- **Public Repository Cleaned**:
  - `README.md` was updated to remove sample development passwords.
  - Development passwords (`founder12345`, `humeen12345`) are documented solely for local sandboxes and require `SEED_ADMIN_PASSWORD` in production.
- **Git Commit Verification**:
  - `git log` and `git status` confirm no `.env` or secret files are tracked in the repository.
  - `.gitignore` rigorously ignores `.env`, `*.db`, `node_modules`, `dist`, `.venv`.
- **Startup Protection**:
  - If `OPENAI_API_KEY` is not configured, the application boots safely in standard ERP mode, returning structured `AI_NOT_CONFIGURED` error messages without crashing.
