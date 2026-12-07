#!/usr/bin/env bash
# Pull the newest code from GitHub and restart.  Run:  sudo bash /opt/ader/deploy/update.sh
set -euo pipefail
cd /opt/ader && git pull --ff-only
systemctl restart ader-api

# daily backup of the results database at 02:00 (keeps 30 copies in /var/lib/ader/backups)
echo "0 2 * * * root bash /opt/ader/deploy/backup.sh >/dev/null 2>&1" > /etc/cron.d/ader-backup
echo "Updated. Results data in /var/lib/ader is kept."
