# HUMEEN OS — AI Configuration & Setup Guide

## 1. Environment Configuration

All AI settings are stored server-side in `backend/.env`. Example template is maintained in `backend/.env.example`:

```env
# -----------------------------------------------------------------------------
# OpenAI AI Multi-Agent & Voice Assistant
# -----------------------------------------------------------------------------
OPENAI_ENABLED=true
OPENAI_API_KEY=your-actual-openai-api-key-here
OPENAI_DEFAULT_MODEL=gpt-4o
OPENAI_REASONING_MODEL=gpt-4o
OPENAI_REALTIME_MODEL=gpt-4o-realtime-preview
OPENAI_AGENT_MAX_TURNS=10
OPENAI_MAX_RETRIES=2
OPENAI_TIMEOUT_SECONDS=30
OPENAI_DAILY_BUDGET=10.00
OPENAI_MONTHLY_BUDGET=100.00
OPENAI_REALTIME_ENABLED=false
```

---

## 2. Safe Local Boot (Zero-Key Safe Mode)
- If `OPENAI_ENABLED=false` or `OPENAI_API_KEY` is not provided:
  - The application starts normally in standard ERP mode.
  - Non-AI modules (CRM, Projects, HRMS, Employees, Auth) function without interruption.
  - Endpoint `/api/v1/ai/health` reports status `AI_NOT_CONFIGURED` or `AI_DISABLED`.
  - Any call to AI execution endpoints cleanly returns an HTTP 503 or structured `AI_NOT_CONFIGURED` error message. Fake mock answers are never returned.

---

## 3. Supported OpenAI Model IDs
- Default Orchestration: `gpt-4o`
- Complex Business Reasoning: `gpt-4o` / `o1-preview` (configurable)
- Browser WebRTC Voice: `gpt-4o-realtime-preview`
