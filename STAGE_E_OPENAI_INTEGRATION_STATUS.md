# HUMEEN OS — Stage E OpenAI Integration Status

- **Integration Mode**: Direct OpenAI Responses API (`openai==3.60.0`) & Realtime Voice Session
- **Status Category**: **IMPLEMENTED_NOT_LIVE_VERIFIED**
- **Date**: 2026-11-27

---

## 1. OpenAI Runtime Architecture

HUMEEN OS integrates with OpenAI through a secure, fail-closed runtime architecture:

1. **Provider Protocol (`app/ai/runner.py`)**:
   - `LiveOpenAIResponsesProvider`: Calls `client.responses.create()` with native function tool declarations.
   - Zero hardcoded mock responses in production paths.
   - Dynamic token counting and budget deduction via `BudgetService`.
2. **Fail-Closed Security Gating**:
   - When `OPENAI_API_KEY` is not present, the system returns `503 Service Unavailable` with error code `AI_NOT_CONFIGURED`.
   - Chat endpoint `POST /api/v1/ai/chat` and Voice session endpoint `POST /api/v1/ai/voice/session` refuse to execute without valid configuration.
3. **Budget & Rate Limiting**:
   - Daily budget ceiling ($10.00 default) and monthly budget ceiling ($200.00 default) loaded dynamically from `ai_budgets` table.
   - Over-budget transactions fail closed before invoking OpenAI endpoints.

---

## 2. Realtime Voice Integration Status

- **Endpoint**: `POST /api/v1/ai/voice/session`
- **Upstream OpenAI Target**: `POST https://api.openai.com/v1/realtime/client_secrets`
- **Credential Model**:
  - Ephemeral client secret (`ek_...`) with configurable TTL (`expires_after.seconds = 600`).
  - Response maps `value`, `expires_at`, and nested `session` metadata.
  - Master `OPENAI_API_KEY` never leaves the backend environment.
- **Session Configuration**:
  - Model: `gpt-4o-realtime-preview`
  - Modalities: `["text", "audio"]`
  - Audio Format: `pcm16` (24kHz input & output)
  - Default Voice: `alloy`
  - Language Support: English (`en`), Tamil (`ta`), Tanglish (`ta-en`)
- **Frontend Mode & WebRTC Readiness**:
  - `VoiceAssistantPage.tsx` features an OpenAI Realtime WebRTC management card that requests ephemeral client secrets via `POST /api/v1/ai/voice/session`.
  - Displays masked ephemeral token (`ek_...•••••••`), session ID, and expiration timestamp.
  - Implements `RTCPeerConnection` initialization with data channel and local description offer for direct browser-to-OpenAI WebRTC connections.
  - Retains browser-native Web Speech API prototype for offline speech testing without requiring active OpenAI credentials.

---

## 3. Operator Verification Workflow

To verify live OpenAI connectivity safely on the host without writing secrets into version control or chat:

```powershell
# Step 1: Run the standalone verification script
python backend/scripts/verify_live_openai.py

# Step 2: Paste the OpenAI API Key at the hidden interactive prompt
# The script will execute a 1-token probe, verify tool schema serialization,
# and test the Realtime session endpoint without persisting the key to disk.
```
