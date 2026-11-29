# Run as OLE's signed-in user, not an SSH logon. Docker credentials/VM features remain on OLE.
$ErrorActionPreference='Continue'
if($env:COMPUTERNAME -ne 'OLE') {throw 'Docker hosting/startup belongs only on OLE.'}
$log=Join-Path $PSScriptRoot 'runtime-evidence'
New-Item -ItemType Directory -Force $log | Out-Null
docker info --format '{{.ServerVersion}}' *> $null
if($LASTEXITCODE -ne 0) {docker desktop start --detach *> (Join-Path $log 'docker-startup.log')}
$deadline=(Get-Date).AddMinutes(5)
do {
    docker info --format '{{.ServerVersion}}' *> $null
    if($LASTEXITCODE -eq 0) {break}
    Start-Sleep -Seconds 5
} while((Get-Date) -lt $deadline)
$ready=$LASTEXITCODE -eq 0
@{observed_at=(Get-Date).ToString('o');docker_ready=$ready;requires_ole_sign_in=$true} | ConvertTo-Json | Set-Content (Join-Path $log 'docker-startup.json') -Encoding UTF8
if(-not $ready) {exit 1}
