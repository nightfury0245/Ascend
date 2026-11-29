# Bounded header-only capture on the dedicated physical cable, for peer MAC/IP discovery.
$ErrorActionPreference='Stop'
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repo 'output/runtime/network-sharing'
$adapter=Get-NetAdapter -Name 'Ethernet 3'
if($adapter.MacAddress -ne 'FC-9D-05-93-04-14' -or $adapter.Status -ne 'Up'){throw 'Expected direct-cable adapter is not up'}
$pktmon=Join-Path $env:WINDIR 'System32/pktmon.exe'
$status=(& $pktmon status | Out-String)
if($status -notmatch 'not running'){throw 'Existing packet monitor session must not be interrupted'}
$filters=(& $pktmon filter list | Out-String)
$filters | Set-Content (Join-Path $evidence 'capture-filters.txt') -Encoding UTF8
$groups=(& $pktmon list --json | Out-String) | ConvertFrom-Json
$components=@(foreach($group in $groups){foreach($component in $group.Components){
    if($component.Type -eq 'Miniport' -and @($component.Properties | Where-Object {$_.Name -eq 'ifIndex' -and $_.Value -eq $adapter.ifIndex}).Count){$component}
}})
if($components.Count -ne 1){throw 'Physical capture component not uniquely identified'}
$etl=Join-Path $evidence 'wired-peer.etl'
& $pktmon start --capture --comp $components[0].Id --pkt-size 128 --file-size 4 --file-name $etl | Out-Null
if($LASTEXITCODE -ne 0){throw 'Header capture did not start'}
try{
    # Generate cable-only discovery traffic as well as listening for the peer.
    & "$env:WINDIR\System32\PING.EXE" -6 -n 2 -w 1000 ('ff02::1%'+$adapter.ifIndex) | Out-Null
    & "$env:WINDIR\System32\PING.EXE" -4 -n 2 -w 1000 -S 192.168.137.1 192.168.137.2 | Out-Null
    Start-Sleep -Seconds 20
}finally{& $pktmon stop | Out-Null}
& $pktmon etl2pcap $etl --out (Join-Path $evidence 'wired-peer.pcapng') | Out-Null
if($LASTEXITCODE -ne 0){throw 'Header conversion failed'}
@{status='captured';interface=$adapter.Name;component=$components[0].Id;duration_seconds=25;packet_bytes=128;wifi_captured=$false} |
    ConvertTo-Json | Set-Content (Join-Path $evidence 'peer-capture-result.json') -Encoding UTF8
