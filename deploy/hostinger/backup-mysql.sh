#!/usr/bin/env bash
set -euo pipefail
BACKUP_DIR="/var/backups/humeen-os"
mkdir -p "$BACKUP_DIR"
TS=$(date +%Y%m%d_%H%M%S)
mysqldump --single-transaction --routines --triggers humeen_erp | gzip > "$BACKUP_DIR/humeen_erp_${TS}.sql.gz"
find "$BACKUP_DIR" -type f -mtime +14 -delete
echo "Backup written: $BACKUP_DIR/humeen_erp_${TS}.sql.gz"
