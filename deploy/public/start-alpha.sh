#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 && $(hostname) == alpha && -f /opt/ascend-public/.prepared ]] || exit 1
cd /opt/ascend-public
docker compose -f compose.alpha.yml config --quiet
docker compose -f compose.alpha.yml up -d --wait --wait-timeout 90
curl -fsS --max-time 15 -H 'Host: ascend.tdklab.online' http://127.0.0.1:8084/play/api/v1/ready
curl -fsS --max-time 15 -H 'Host: ascend.tdklab.online' http://127.0.0.1:8084/play/api/v1/auth/status
bad=$(curl -sk --max-time 10 -o /dev/null -w '%{http_code}' https://192.168.1.7:18443/api/v1/ready)
[[ $bad == 400 || $bad == 403 ]] || { echo "Unauthenticated mTLS request was not rejected: $bad"; exit 1; }
preview=$(curl -s --max-time 10 -o /dev/null -w '%{http_code}' http://127.0.0.1:8084/preview/)
[[ $preview == 404 ]] || { echo 'Private preview unexpectedly available'; exit 1; }
baseline=$(cat baseline-path)
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' player-system-web-1 player-system-backend-1 player-system-db-1 >existing-containers-after.txt
cmp "$baseline/existing-containers.txt" existing-containers-after.txt
curl -fsS --max-time 10 http://127.0.0.1:8083/api/v1/ready
echo "New origin and OLE API ready; unauthenticated TLS rejected ($bad), preview blocked, old container identities/start times unchanged."
