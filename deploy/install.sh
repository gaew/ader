#!/usr/bin/env bash
# StepMat 9: install/update on Ubuntu.  Run:  sudo bash /opt/ader/deploy/install.sh
set -euo pipefail
APP=/opt/ader
SITE=/etc/nginx/sites-available/default

if systemctl is-active --quiet apache2; then
  echo "This server already runs Apache on port 80. Stop: tell Claude, the setup needs an Apache version."; exit 1
fi
apt-get update -y
apt-get install -y nginx python3 git

mkdir -p /var/lib/ader && chown www-data:www-data /var/lib/ader

cp "$APP/deploy/ader-api.service" /etc/systemd/system/ader-api.service
systemctl daemon-reload
systemctl enable --now ader-api
systemctl restart ader-api

# daily backup of the results database at 02:00 (keeps 30 copies in /var/lib/ader/backups)
echo "0 2 * * * root bash /opt/ader/deploy/backup.sh >/dev/null 2>&1" > /etc/cron.d/ader-backup

cp "$APP/deploy/nginx-ader.conf" /etc/nginx/snippets/ader.conf
if ! grep -q "snippets/ader.conf" "$SITE"; then
  # add the include line right after the first "server_name" line of the default site
  sed -i '0,/^\s*server_name/s//\tinclude snippets\/ader.conf;\n\tserver_name/' "$SITE"
fi
nginx -t
systemctl reload nginx

sleep 1
curl -fsS http://127.0.0.1/ader/api/health && echo "  <- API OK"
curl -fsS -o /dev/null -w "page HTTP %{http_code}\n" http://127.0.0.1/ader/
echo "Done: open http://$(curl -fsS https://checkip.amazonaws.com 2>/dev/null || echo SERVER-IP)/ader/"
