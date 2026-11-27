# HUMEEN OS — Known Issues & Technical Environment Notes

## 1. Host Runtime Limitations
1. **Docker CLI Not Installed**:
   - Host machine does not currently have Docker Desktop installed.
   - Containerized services in `docker-compose.yml` (`mysql:8.4`, `redis:7-alpine`) require Docker Desktop to be launched.
2. **Native MySQL 8.4 Daemon**:
   - Port 3306 is not active natively on this Windows machine.
   - Codebase is architected with `PyMySQL` and MySQL 8.4 compatibility, but local test runs use SQLite dialect (`humeen.db`).
   - Native MySQL 8.4 integration verification remains pending until a MySQL instance is bound.

## 2. OpenAI Subsystem Status
1. **Zero Fake Agents**:
   - In Stage B, all agents in the registry are truthfully marked as `NOT_IMPLEMENTED` or `NOT_READY`. No mock replies or fake executions are permitted.
2. **Zero-Key Safe Boot**:
   - When `OPENAI_API_KEY` is empty, `/api/v1/ai/health` reports `AI_NOT_CONFIGURED` without crashing the core ERP.
