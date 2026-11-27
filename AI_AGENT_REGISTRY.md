# HUMEEN OS — Agent Registry & Readiness Semantics (Stage B)

## 1. Semantics Definition

To eliminate any ambiguity and prevent reporting false "ACTIVE" agents:

- **`module_status`**: Reflects whether the underlying backend business functionality and tested Python services exist.
  - `READY`: Backend models, services, and APIs exist and pass tests.
  - `NOT_READY`: Backend module is not yet implemented (e.g. Finance, Payroll).
  - `ERROR`: Backend module has failing tests or broken dependencies.
- **`agent_status`**: Reflects whether an actual OpenAI agent with system prompt, tool bindings, and verified execution loop is operational.
  - `ACTIVE`: Implemented, tested, and actively taking turns with OpenAI SDK.
  - `DISABLED`: Implemented but toggled off by administrator.
  - `NOT_IMPLEMENTED`: Underlying module is ready, but agent prompt/tools are pending implementation.
  - `NOT_READY`: Underlying business module is missing.
  - `ERROR`: Agent configuration or model error.

---

## 2. Registry Catalog (9 Agents)

| Agent ID | Display Name | Department | Module Status | Agent Status | Allowed Tools in Stage B | Target Implementation Stage |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `founder_orchestrator` | Founder Orchestrator | Executive | **READY** | **NOT_IMPLEMENTED** | Planning & Routing Tools | **Stage C** |
| `hr_specialist` | HR & People Operations | Human Resources | **READY** | **NOT_IMPLEMENTED** | HRMS, Attendance, Leave Tools | **Stage C** |
| `crm_specialist` | CRM & Pipeline Agent | Sales & CRM | **READY** | **NOT_IMPLEMENTED** | Leads, Deals, Stages Tools | **Stage C** |
| `project_specialist`| Project & Delivery Agent| Engineering | **READY** | **NOT_IMPLEMENTED** | Tasks, Gantt, DWR Tools | **Stage C** |
| `finance_specialist`| Finance & Ledger Agent | Finance | **NOT_READY** | **NOT_READY** | *None* | **Phase 4** |
| `sales_specialist` | Sales & Quotes Agent | Sales | **NOT_READY** | **NOT_READY** | *None* | **Phase 4** |
| `support_specialist`| Customer Support Agent | Support | **NOT_READY** | **NOT_READY** | *None* | **Phase 5** |
| `document_specialist`| Document Agent | Operations | **NOT_READY** | **NOT_READY** | *None* | **Phase 5** |
| `automation_specialist`| Automation Agent | Operations | **NOT_READY** | **NOT_READY** | *None* | **Stage F** |

---

## 3. Summary Count
- **Total Agents**: 9
- **Active Agents**: 0 *(Honest Stage B state — no mock or fake execution)*
- **Pending Implementation (Ready Modules)**: 4 (Founder, HR, CRM, Projects)
- **Pending Future Business Modules**: 5 (Finance, Sales, Support, Documents, Automation)
