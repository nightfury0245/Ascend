# Stop only this task's temporary listener and remove its named firewall exception.
$ErrorActionPreference='Stop'
$rule='Ascend-Alpha-Temporary-Setup'
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repo 'output/runtime/network-sharing'
$listener=Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
if($listener){
    $process=Get-CimInstance Win32_Process -Filter ('ProcessId='+$listener.OwningProcess)
    if($process.CommandLine -notlike ('*'+(Join-Path $PSScriptRoot 'serve-alpha-setup.py')+'*')){throw 'Port belongs to another process; refusing to stop it'}
    Stop-Process -Id $listener.OwningProcess -ErrorAction Stop
}
$deadline=[DateTime]::UtcNow.AddSeconds(10)
while((Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue) -and [DateTime]::UtcNow -lt $deadline){Start-Sleep -Milliseconds 200}
if(Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue){Remove-NetFirewallRule -Name $rule}
if((Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue) -or (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue)){throw 'Temporary setup cleanup incomplete'}
@{status='closed';listener_absent=$true;firewall_rule_absent=$true;completed_utc=[DateTime]::UtcNow.ToString('o')} |
    ConvertTo-Json | Set-Content (Join-Path $evidence 'setup-cleanup-result.json') -Encoding UTF8
