# Roll back only this mitigation's settings. Never imports the whole BCD store or alters VM disks.
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'ALKETRON_PC') {throw 'This rollback belongs only on the desktop.'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {throw 'Rollback requires an administrator PowerShell.'}
$repoRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repoRoot 'output/rca/2026-11-14/hyperv-removal'
$before=Get-Content (Join-Path $evidence 'features-before.json') -Raw | ConvertFrom-Json
foreach($feature in $before | Where-Object State -eq 'Enabled') {Enable-WindowsOptionalFeature -Online -FeatureName $feature.FeatureName -All -NoRestart | Out-Null}
$registry=Get-Content (Join-Path $evidence 'registry-before.json') -Raw | ConvertFrom-Json
foreach($item in $registry) {
    if($item.exists) {New-ItemProperty -LiteralPath $item.path -Name $item.name -PropertyType DWord -Value $item.value -Force | Out-Null}
    else {Remove-ItemProperty -LiteralPath $item.path -Name $item.name -ErrorAction SilentlyContinue}
}
$bcd=Get-Content (Join-Path $evidence 'bcd-before.txt') -Raw
if($bcd -match '(?m)^hypervisorlaunchtype\s+(\S+)') {& bcdedit.exe /set '{current}' hypervisorlaunchtype $Matches[1]}
else {& bcdedit.exe /deletevalue '{current}' hypervisorlaunchtype}
if($LASTEXITCODE -ne 0) {throw 'Boot-setting restoration needs review'}
$docker=Get-Content (Join-Path $evidence 'docker-startup-before.json') -Raw | ConvertFrom-Json
if($docker.exists) {New-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'Docker Desktop' -PropertyType String -Value $docker.value -Force | Out-Null}
'Prior virtualization settings restored. Restart required; no restart was initiated.'
