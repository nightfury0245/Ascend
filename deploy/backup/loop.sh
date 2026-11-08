#!/bin/sh
# Sleep until BACKUP_TIME (local, HH:MM) every day, then run /backup.sh. No cron daemon needed.
set -u
while true; do
  now=$(date +%s)
  target=$(date -d "$(date +%Y-%m-%d) ${BACKUP_TIME:-02:30}" +%s 2>/dev/null || date -D '%Y-%m-%d %H:%M' -d "$(date +%Y-%m-%d) ${BACKUP_TIME:-02:30}" +%s)
  [ "$target" -le "$now" ] && target=$((target + 86400))
  echo "next backup at $(date -d "@$target" 2>/dev/null || date -r "$target")"
  sleep $((target - now))
  /backup.sh || echo "$(date -Iseconds) BACKUP FAILED" >&2
done
