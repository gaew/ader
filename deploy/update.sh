#!/usr/bin/env bash
# Pull the newest code from GitHub and restart.  Run:  sudo bash /opt/ader/deploy/update.sh
set -euo pipefail
cd /opt/ader && git pull --ff-only
systemctl restart ader-api
echo "Updated. Results data in /var/lib/ader is kept."
