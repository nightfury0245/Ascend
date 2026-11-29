# Active A only. Historical B is deliberately excluded from ordinary startup.
$ErrorActionPreference='Continue'
$ProgressPreference='SilentlyContinue'
Set-Location -LiteralPath $PSScriptRoot
docker compose up -d --no-build --pull never --wait --wait-timeout 120 db_a backend_a web_a
if($LASTEXITCODE -ne 0){throw 'Ascend A startup failed; inspect the active-A runbook.'}
Invoke-RestMethod http://127.0.0.1:8082/api/v1/ready -ErrorAction Stop | ConvertTo-Json
# No seeding, image rebuilding, data reset or archived-B startup.
