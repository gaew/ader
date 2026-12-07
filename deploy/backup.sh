#!/usr/bin/env bash
# Copy the results database to /var/lib/ader/backups (keeps the newest 30 copies).
# Run by hand:  sudo bash /opt/ader/deploy/backup.sh      (install.sh also runs it daily at 02:00)
set -euo pipefail
DB=/var/lib/ader/results.db
OUT=/var/lib/ader/backups
mkdir -p "$OUT"
[ -f "$DB" ] || { echo "no database yet"; exit 0; }
F="$OUT/results-$(date +%Y%m%d-%H%M).db"
python3 -c "import sqlite3,sys; s=sqlite3.connect(sys.argv[1]); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()" "$DB" "$F"
ls -1t "$OUT"/results-*.db | tail -n +31 | xargs -r rm -f
echo "Backup saved: $F"
