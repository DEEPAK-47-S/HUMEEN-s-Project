# HUMEEN OS — Known Issues & Environment Constraints

**Last Updated:** 2026-11-27  
**Branch:** `main` (Stage C Remediation applied locally; unpushed)

---

## 1. Stage C Blockers — Status Summary

All 9 code, test, and security blockers identified in the Stage C audit (`de02400`) have been **RESOLVED** and verified:
- Keyword-based `AIRunner` routing replaced with `OpenAIProviderProtocol` / `LiveOpenAIResponsesProvider` (`client.responses.create`).
- Title Case vs UPPERCASE status filter mismatches fixed across HR, CRM, and Project read tools.
- 14 real write tools implemented (`8 LEVEL_A`, `6 LEVEL_B`), plus explicit `NOT_IMPLEMENTED` blocking on unbuilt Finance/Payroll/Termination tools.
- `ApprovalService.action_approval()` executes allowlisted `LEVEL_B` ERP actions with self-approval protection, strict state validation, company isolation, requester branch-scope preservation, `execution_result` persistence, and `AuditLog` auditability.
- `POST /api/v1/ai/chat` enforces specialist `AgentRolePolicy` RBAC; `ExecutionService.list_executions()` enforces `company_id` filtering; `AIGuardrails` avoids English false positives.
- `AgentRegistry` computes `ACTIVE` / `DISABLED` / `NOT_READY` honestly at runtime.
- `backend/seed.py` syntax & production credential enforcement repaired.
- Weakened tests in `test_phase3_hrms.py` and `test_stage_b_ai_foundation.py` restored cleanly with isolated temp-DB pytest fixtures (`conftest.py`).
- Demo credentials in `LoginPage.tsx` gated behind `import.meta.env.DEV` (verified absent from production JS bundle).

---

## 2. Open Constraints & Deferred Capabilities

1. **MySQL 8.4 Runtime Unverified (Host Limitation)**:
   - Docker Desktop/CLI is not installed and MySQL 8.4 is not running on `127.0.0.1:3306`. All verification runs so far execute against SQLite (with `PRAGMA foreign_keys=ON`). Production SQL validation on MySQL 8.4 remains mandatory prior to go-live.
2. **Redis 7 & Live Celery Broker Execution Unverified (Host Limitation)**:
   - `backend/app/tasks/worker.py` (`health_ping`, `expire_stale_ai_approvals`) is implemented and directly unit-tested, and `redis==8.2.0` + `celery==5.7.0` are installed, **but live Redis broker queuing could not run without Redis on `127.0.0.1:6379`**.
3. **No Live OpenAI API Key Configured in `.env`**:
   - `backend/.env` leaves `OPENAI_API_KEY=` blank and `OPENAI_ENABLED` unset (`False`). Multi-turn OpenAI tool-calling execution has been verified via injectable `MockOpenAIResponsesProvider`, not a live outbound HTTPS call to OpenAI servers.
4. **Unimplemented Phase 4–6 Domains & Agents**:
   - `finance_specialist`, `sales_specialist`, `support_specialist`, `document_specialist`, and `automation_specialist` remain explicitly `NOT_READY`.
   - `convert_candidate_to_employee`, `update_employee_salary`, `terminate_employee`, `publish_payroll`, and `approve_payment` remain explicitly `NOT_IMPLEMENTED` pending Phase 4–5 Finance/Payroll backend services.
5. **Working Tree Note (`HUSEEM` vs `HUMEEN` Directory Path)**:
   - Workspace resides at `c:\deepak\coding\HUSEEM AI Company`, while the Python virtual environment resides at `c:\deepak\coding\HUMEEN AI Company\backend\python\.venv`.
6. **Git Commit History Note**:
   - Historical commits on `main` still contain local dev/test strings (`founder12345`, etc.); history was not rewritten. Nothing was pushed to GitHub.
7. **Live Dev Servers Running During Session**:
   - Background dev tasks (`uvicorn` on `:8000` and `vite` on `:5173`) were running earlier in the conversation; if left open in dev mode, restart backend to pick up latest Stage C Remediation Python changes.
