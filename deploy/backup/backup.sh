#!/bin/sh
# One backup now: pg_dump custom format, optionally encrypted with age, then prune old files.
set -eu
stamp=$(date +%Y-%m-%d_%H%M)
out="/backups/player_${stamp}.dump"
pg_dump -Fc --no-owner -f "${out}.partial"
if [ -n "${BACKUP_AGE_RECIPIENT:-}" ]; then
  age -r "$BACKUP_AGE_RECIPIENT" -o "${out}.age" "${out}.partial" && rm -f "${out}.partial"
  out="${out}.age"
else
  mv "${out}.partial" "$out"
fi
pg_restore --list "$out" >/dev/null 2>&1 || [ -n "${BACKUP_AGE_RECIPIENT:-}" ] || { echo "backup verification failed: $out" >&2; exit 1; }
find /backups -name 'player_*.dump*' -mtime +"${BACKUP_KEEP_DAYS:-14}" -delete
echo "$(date -Iseconds) backup ok: $out ($(du -h "$out" | cut -f1))"
