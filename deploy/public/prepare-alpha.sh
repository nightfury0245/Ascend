#!/usr/bin/env bash
# Additive preparation only: no existing container, edge route or DB is replaced.
set -euo pipefail
umask 077
[[ $EUID == 0 && $(hostname) == alpha ]] || exit 1
[[ $(cat /sys/class/net/eno1/address) == b4:b6:86:91:e4:38 ]] || exit 1
root=/opt/ascend-public
[[ ! -e $root ]] || { echo 'Public deployment directory already exists; inspect before repeating preparation.'; exit 1; }
curl -fsS --max-time 10 http://127.0.0.1:8083/api/v1/ready >/dev/null
backup=/var/backups/ascend-public/$(date -u +%Y%m%d-%H%M%S)
install -d -m 700 "$backup" "$root" "$root/pki" "$root/tls" "$root/server-export"
docker inspect --format '{{.Name}} {{.Id}} {{.Image}} {{.State.StartedAt}}' player-system-web-1 player-system-backend-1 player-system-db-1 >"$backup/existing-containers.txt"
docker exec player-system-db-1 pg_dump -U player -d player -Fc >"$backup/existing-alpha.dump"
docker exec -i player-system-db-1 pg_restore -l <"$backup/existing-alpha.dump" >"$backup/existing-alpha-catalogue.txt"
docker exec player-system-db-1 psql -U player -d player -Atc 'select count(*) from players' >"$backup/existing-player-count.txt"
curl -fsS --max-time 10 http://127.0.0.1:8083/api/v1/ready >"$backup/existing-ready.json"
sha256sum "$backup/existing-alpha.dump" >"$backup/existing-alpha.dump.sha256"
printf '%s\n' "$backup" >"$root/baseline-path"

openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out "$root/pki/ca.key"
openssl req -x509 -new -sha256 -days 3650 -key "$root/pki/ca.key" -out "$root/pki/ca.crt" -subj /CN=Ascend-Public-Internal-CA -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign,cRLSign
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out "$root/server-export/server.key"
openssl req -new -key "$root/server-export/server.key" -out "$root/pki/server.csr" -subj /CN=ascend-api.internal
cat >"$root/pki/server.ext" <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:ascend-api.internal,IP:192.168.1.7
EOF
openssl x509 -req -sha256 -days 365 -in "$root/pki/server.csr" -CA "$root/pki/ca.crt" -CAkey "$root/pki/ca.key" -CAcreateserial -out "$root/server-export/server.crt" -extfile "$root/pki/server.ext"
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:prime256v1 -out "$root/tls/client.key"
openssl req -new -key "$root/tls/client.key" -out "$root/pki/client.csr" -subj /CN=alpha-ascend-public
cat >"$root/pki/client.ext" <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
EOF
openssl x509 -req -sha256 -days 365 -in "$root/pki/client.csr" -CA "$root/pki/ca.crt" -CAkey "$root/pki/ca.key" -CAserial "$root/pki/ca.srl" -out "$root/tls/client.crt" -extfile "$root/pki/client.ext"
cp "$root/pki/ca.crt" "$root/tls/ca.crt"
cp "$root/pki/ca.crt" "$root/server-export/ca.crt"
openssl verify -CAfile "$root/pki/ca.crt" -purpose sslserver "$root/server-export/server.crt"
openssl verify -CAfile "$root/pki/ca.crt" -purpose sslclient "$root/tls/client.crt"
touch "$root/.prepared"
echo 'Alpha preparation complete: private baseline/DB dump and isolated TLS files; existing site unchanged.'
