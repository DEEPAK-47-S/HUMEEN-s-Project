# HUMEEN OS — Hostinger VPS Production Readiness

- **Target**: Ubuntu 24.04 Hostinger VPS (Nginx + FastAPI systemd + MySQL 8.4 + Redis + Celery + Certbot SSL)
- **Templates Created**:
  - `.env.production.example` (placeholders only)
  - `deploy/hostinger/nginx.conf` (SPA static + `/api/` + `/ws/` WebSocket upgrade)
  - `deploy/hostinger/api.service` (FastAPI systemd unit)
  - `deploy/hostinger/setup-server.sh` (UFW + base packages)
  - `deploy/hostinger/backup-mysql.sh` (daily gzipped `mysqldump` with 14-day retention)
- **Status**: Templates ready; not deployed to Hostinger yet.
