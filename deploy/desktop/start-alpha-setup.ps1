# Elevated temporary delivery listener; removes only its own firewall rule on exit.
param([switch]$Restart)
$ErrorActionPreference='Stop'
$rule='Ascend-Alpha-Temporary-Setup'
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repo 'output/runtime/network-sharing'
$listener=Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
if($listener -and $Restart){
    $process=Get-CimInstance Win32_Process -Filter ('ProcessId='+$listener.OwningProcess)
    if($process.CommandLine -notlike ('*'+(Join-Path $PSScriptRoot 'serve-alpha-setup.py')+'*')){throw 'Port belongs to another process; refusing to stop it'}
    Stop-Process -Id $listener.OwningProcess -ErrorAction Stop
    $stopDeadline=[DateTime]::UtcNow.AddSeconds(10)
    while((Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue) -and [DateTime]::UtcNow -lt $stopDeadline){Start-Sleep -Milliseconds 200}
}
if(Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue){throw 'Setup port already occupied'}
if(Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue){throw 'Existing setup rule needs review'}
try{
    New-NetFirewallRule -Name $rule -DisplayName 'Ascend temporary Alpha cable setup' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8787 -LocalAddress @('192.168.1.171','192.168.137.1') -RemoteAddress @('192.168.1.2','192.168.137.2') -InterfaceAlias @('Wi-Fi 2','Ethernet 3') -Profile Any | Out-Null
    & 'C:\Program Files\Python312\python.exe' (Join-Path $PSScriptRoot 'serve-alpha-setup.py') *> (Join-Path $evidence 'setup-server.log')
}finally{
    Remove-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue
    @{status='stopped';completed_utc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content (Join-Path $evidence 'setup-server-stopped.json') -Encoding UTF8
}
