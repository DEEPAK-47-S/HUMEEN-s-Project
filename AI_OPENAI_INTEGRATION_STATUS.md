# HUMEEN OS — OpenAI Integration Status Report (Post-Stage C Remediation)

**Updated:** 2026-11-27  
**Audited Scope:** `backend/app/ai/*`, `backend/requirements.txt`, Python `.venv`, `frontend/dist/*`

---

## 1. Verified Packages in Active Virtualenv (`C:\deepak\coding\HUMEEN AI Company\backend\python\.venv`)

| Package | Pinned in `backend/requirements.txt` | Installed Version | Verified Role |
| :--- | :--- | :--- | :--- |
| `openai` | `openai==3.60.0` | `3.60.0` | Official OpenAI Python SDK (`hasattr(OpenAI, 'responses') == True`) wrapped by `LiveOpenAIResponsesProvider` |
| `pytest` | `pytest==9.2.0` | `9.2.0` | Test runner (`pip check`: no broken requirements) |
| `pytest-asyncio` | `pytest-asyncio==1.5.0` | `1.5.0` | Async pytest support |
| `redis` | `redis==8.2.0` | `8.2.0` | Python Redis client for Celery broker/cache integration |
| `celery` | `celery==5.7.0` | `5.7.0` | Worker task queue (`app/tasks/worker.py`) |
| `openai-agents` | Not installed | Not installed | Not required; OpenAI Responses API (`client.responses.create`) + `OpenAIProviderProtocol` used cleanly |

---

## 2. Execution Architecture (`OpenAIProviderProtocol` & `AIRunner`)

1. **Genuine Responses API Architecture (`backend/app/ai/provider.py`)**:
   - `LiveOpenAIResponsesProvider.create_response()` calls `self._client.responses.create(model=..., instructions=..., input=..., tools=..., previous_response_id=...)`.
   - Extracts `function_call` items (`id`, `call_id`, `name`, `arguments`), `output_text`, and `response.usage` (`input_tokens`, `output_tokens`, `total_tokens`).
   - Maps OpenAI SDK exceptions cleanly (`RateLimitError -> 429`, `APITimeoutError -> 504`, `AuthenticationError -> 503`, `APIError -> 502`).
2. **Removed Keyword Routing (`backend/app/ai/runner.py`)**:
   - All hardcoded `if/elif` substring matching (`_execute_hr_specialist`, `_execute_crm_specialist`, etc.) and fabricated formula tokens (`150 + len(message)//4`) were deleted.
   - `_run_agent_execution()` executes a bounded Responses API multi-turn loop (`max_turns` up to `10` for specialists, `15` for `founder_orchestrator`), returning `function_call_output` JSON back with `previous_response_id` until terminal assistant text or `LEVEL_B` approval pause (`WAITING_APPROVAL`).
3. **Deterministic Key-Free Testing (`OpenAIProviderProtocol`)**:
   - `AIRunner.set_provider_override(mock_provider)` allows `pytest` to exercise `/api/v1/ai/chat`, tool-schema passing, `previous_response_id` chaining, token accumulation, orchestrator delegation, and SDK/provider failure codes without external OpenAI network calls.
4. **Honest Token & Cost Accounting (`usage_service.py`, `models/ai.py`)**:
   - Tokens come strictly from provider `response.usage`.
   - Unknown models without entries in `UsageService.MODEL_PRICING` persist `estimated_cost = None` (`NULL`) rather than fabricating `$0.0000`.
5. **Health & Readiness Modes (`config.py`, `registry.py`)**:
   - `OPENAI_ENABLED=False` -> `AI_DISABLED` (`active_agents=0`, 4 implemented agents `DISABLED`).
   - `OPENAI_ENABLED=True` + missing `OPENAI_API_KEY` -> `AI_NOT_CONFIGURED` (`active_agents=0`; `/chat` persists and returns `NOT_CONFIGURED` with 0 external calls).
   - `OPENAI_ENABLED=True` + valid `OPENAI_API_KEY` -> `AI_READY` (`active_agents=4`, `total_agents=9`; 5 unimplemented domain agents strictly `NOT_READY`).

---

## 3. Known Open Runtime Gap (Live OpenAI Network Call)
- `backend/.env` currently leaves `OPENAI_API_KEY=` empty. Therefore, **a live network request to `api.openai.com` with a real billing key has NOT been executed yet**; provider contract compliance, multi-turn function calling, and HTTP error translation were verified against `MockOpenAIResponsesProvider` in `pytest` while `LiveOpenAIResponsesProvider` fails closed on missing key (`AINotConfiguredException`).
- Frontend static checks confirmed zero `OPENAI_API_KEY` or `sk-` tokens exist in `frontend/dist/assets/index-BhoaBdX8.js`.
