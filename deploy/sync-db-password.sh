#!/bin/sh
# Make Postgres accept the POSTGRES_PASSWORD that is currently in deploy/.env.
#
# Postgres stores its password only on the very first start. If .env changes afterwards, the backend logs
#   FATAL: password authentication failed for user "player"
# This script updates the stored password to match .env. All data is kept.
# It works because connections from inside the db container itself don't need a password.
set -eu
cd "$(dirname "$0")"

echo "Starting the database (recreated if .env changed)…"
docker compose up -d --wait db

echo "Setting the database password to the one in .env…"
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v pw="$POSTGRES_PASSWORD"' <<'SQL'
ALTER USER player PASSWORD :'pw';
SQL

echo "Restarting the app…"
docker compose up -d --wait
docker compose ps
echo "Done. Check: curl -s localhost:${WEB_PORT:-8080}/api/v1/ready"
