# Elevated, read-only network inventory. No sharing/bridge/firewall changes.
$ErrorActionPreference='Stop'
$adapter=Get-NetAdapter -Name 'Ethernet 3'
if($adapter.MacAddress -ne 'FC-9D-05-93-04-14'){throw 'Unexpected Ethernet adapter'}
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repo 'output/runtime/network-sharing'
New-Item -ItemType Directory -Force $evidence | Out-Null
& "$env:WINDIR\System32\pktmon.exe" list --json | Set-Content (Join-Path $evidence 'components.json') -Encoding UTF8
& "$env:WINDIR\System32\pktmon.exe" status | Set-Content (Join-Path $evidence 'capture-status.txt') -Encoding UTF8
$share=New-Object -ComObject HNetCfg.HNetShare
$sharing=@(foreach($connection in $share.EnumEveryConnection()){
    $properties=$share.NetConnectionProps.Invoke($connection)
    $config=$share.INetSharingConfigurationForINetConnection.Invoke($connection)
    [pscustomobject]@{name=$properties.Name;guid=$properties.Guid;enabled=$config.SharingEnabled;
        type=if($config.SharingEnabled){$config.SharingConnectionType}else{$null}}
})
@{sharing=$sharing;nat=@(Get-NetNat | Select-Object Name,InternalIPInterfaceAddressPrefix,ExternalIPInterfaceAddressPrefix);
    ethernet=@(Get-NetIPInterface -InterfaceIndex $adapter.ifIndex | Select-Object AddressFamily,Dhcp,IgnoreDefaultRoutes,RouterDiscovery)} |
    ConvertTo-Json -Depth 7 | Set-Content (Join-Path $evidence 'sharing-inventory.json') -Encoding UTF8
