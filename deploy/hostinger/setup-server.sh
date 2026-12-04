#!/usr/bin/env bash
set -euo pipefail
# Run as root on Ubuntu 24.04 Hostinger VPS
apt-get update && apt-get install -y nginx mysql-server redis-server python3-venv nodejs npm certbot python3-certbot-nginx
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable
echo "Base packages and firewall configured. Configure MySQL least-privilege user, .env.production, systemd units, and certbot SSL next."
