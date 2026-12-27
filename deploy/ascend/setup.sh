#!/bin/sh
# Makes .env with fresh secrets the first time, and never changes an existing secret. Then:
#   docker compose up -d --build --wait
#   ./founders invite "Priya"
set -eu
cd "$(dirname "$0")"
umask 077
release=$(cat ../../RELEASE 2>/dev/null || git -C ../.. rev-parse --short HEAD)
if [ ! -f .env ]; then
  [ -n "${1:-}" ] || { echo "Usage: ./setup.sh https://the-public-address" >&2; exit 1; }
  secret() { head -c "$1" /dev/urandom | od -An -tx1 | tr -d ' \n'; }
  { echo "PUBLIC_URL=$1"; echo "WEB_PORT=8085"; echo "POSTGRES_PASSWORD=$(secret 24)"; echo "JWT_SECRET=$(secret 48)"; echo "RELEASE=$release"; } > .env
  echo "Made .env"
else
  sed -i "s/^RELEASE=.*/RELEASE=$release/" .env
  echo "Kept .env; release is now $release"
fi
mkdir -p backups
docker compose config -q && echo "Settings are complete"
