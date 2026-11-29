# Guard the dedicated Linux cable. This does not enable sharing, bridge networks or deploy Ascend.
param([ValidateSet('Audit','Guard')][string]$Action='Audit', [ValidateSet(24,30)][int]$PrefixLength=30)
$ErrorActionPreference='Stop'
$expectedMac='FC-9D-05-93-04-14'
$adapter=Get-NetAdapter -Name 'Ethernet 3'
if($adapter.MacAddress -ne $expectedMac -or $adapter.InterfaceDescription -ne 'Intel(R) Ethernet Controller I226-V'){
    throw 'Dedicated physical Ethernet adapter identity changed; no settings were changed.'
}
$upstream=Get-NetAdapter -Name 'Wi-Fi 2'
if($upstream.Status -ne 'Up'){throw 'Wi-Fi upstream is not up; no settings were changed.'}
$downstreamIp='192.168.137.1'
if(@(Get-NetRoute -AddressFamily IPv4 | Where-Object { $_.DestinationPrefix -eq '192.168.137.0/24' -and $_.InterfaceIndex -ne $adapter.ifIndex }).Count){
    throw 'The proposed private cable subnet is already used by another interface.'
}
$before=@(Get-NetIPInterface -InterfaceIndex $adapter.ifIndex | ForEach-Object {
    [pscustomobject]@{family=[string]$_.AddressFamily;dhcp=[string]$_.Dhcp;automatic_metric=[string]$_.AutomaticMetric;
        metric=$_.InterfaceMetric;ignore_default_routes=[string]$_.IgnoreDefaultRoutes;router_discovery=[string]$_.RouterDiscovery}
})
if($Action -eq 'Audit'){
    [pscustomobject]@{action='read_only';adapter=$adapter.Name;mac=$adapter.MacAddress;upstream=$upstream.Name;interfaces=$before} | ConvertTo-Json -Depth 5
    exit 0
}
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if(-not ([Security.Principal.WindowsPrincipal]$identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
    throw 'Administrator access is required for the per-interface route guard.'
}
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repo 'output/runtime/network-sharing'
New-Item -ItemType Directory -Force -Path $evidence | Out-Null
$stamp=[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
[pscustomobject]@{created_utc=[DateTime]::UtcNow.ToString('o');adapter_guid=[string]$adapter.InterfaceGuid;mac=$adapter.MacAddress;
    interfaces=$before;addresses=@(Get-NetIPAddress -InterfaceIndex $adapter.ifIndex | Select-Object IPAddress,PrefixLength,AddressFamily);
    dns=@(Get-DnsClientServerAddress -InterfaceIndex $adapter.ifIndex | Select-Object AddressFamily,ServerAddresses);
    routes=@(Get-NetRoute -InterfaceIndex $adapter.ifIndex | Select-Object DestinationPrefix,NextHop,RouteMetric)
} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $evidence ('before-'+$stamp+'.json')) -Encoding UTF8
try{
    if(@(Get-NetFirewallProfile -PolicyStore ActiveStore | Where-Object { -not $_.Enabled }).Count){
        throw 'A firewall profile is disabled; DHCP blocking cannot be claimed.'
    }
    $ruleName='Ascend-Downstream-Block-DHCP4-Client'
    if(-not (Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue)){
        New-NetFirewallRule -Name $ruleName -DisplayName 'Ascend downstream: reject DHCP-client replies' `
            -Direction Inbound -InterfaceAlias $adapter.Name -Protocol UDP -LocalPort 68 -RemotePort 67 `
            -Action Block -Enabled True -Profile Any | Out-Null
    }
    foreach($family in @('IPv4','IPv6')){
        Set-NetIPInterface -InterfaceIndex $adapter.ifIndex -AddressFamily $family -IgnoreDefaultRoutes Enabled `
            -AutomaticMetric Disabled -InterfaceMetric 5000 -RouterDiscovery Disabled
    }
    # Disconnected Intel Ethernet reports IPEnabled=false and retains its inactive DHCP state.
    # Block incoming DHCP replies now; finish static addressing when the cable link is up.
    if($adapter.Status -eq 'Up'){
    $mask=if($PrefixLength -eq 30){'255.255.255.252'}else{'255.255.255.0'}
    $networkArguments=@('interface','ipv4','set','address',('name='+$adapter.ifIndex),'source=static',('address='+$downstreamIp),('mask='+$mask),'gateway=none','store=persistent')
    & "$env:WINDIR\System32\netsh.exe" @networkArguments | Out-Null
    if($LASTEXITCODE -ne 0){throw 'Static downstream address configuration failed.'}
    $dnsArguments=@('interface','ipv4','set','dnsservers',('name='+$adapter.ifIndex),'source=static','address=none','register=none','validate=no')
    & "$env:WINDIR\System32\netsh.exe" @dnsArguments | Out-Null
    if($LASTEXITCODE -ne 0){throw 'Downstream DNS clearing failed.'}
    # Windows can retain an old DHCP DNS value after DHCP is disabled. Accept only
    # the current trusted Wi-Fi resolver; never accept a resolver from this cable.
    $trustedDns=@((Get-DnsClientServerAddress -InterfaceIndex $upstream.ifIndex -AddressFamily IPv4).ServerAddresses)
    $wiredDns=@((Get-DnsClientServerAddress -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4).ServerAddresses)
    if(@($wiredDns | Where-Object {$_ -notin $trustedDns}).Count){throw 'Unexpected wired DNS server remains.'}
    }
    Set-NetIPInterface -InterfaceIndex $adapter.ifIndex -AddressFamily IPv6 -Dhcp Disabled
    $after=@(Get-NetIPInterface -InterfaceIndex $adapter.ifIndex)
    if(@($after | Where-Object { $_.IgnoreDefaultRoutes -ne 'Enabled' -or $_.RouterDiscovery -ne 'Disabled' }).Count){
        throw 'Route guard verification failed; inspect the saved before state.'
    }
    $rule=Get-NetFirewallRule -Name $ruleName -PolicyStore ActiveStore
    $ports=$rule | Get-NetFirewallPortFilter
    $interfaces=$rule | Get-NetFirewallInterfaceFilter
    if($rule.Enabled -ne 'True' -or $rule.Action -ne 'Block' -or $rule.Direction -ne 'Inbound' -or $ports.LocalPort -ne '68' -or $ports.RemotePort -ne '67' -or $interfaces.InterfaceAlias -notcontains $adapter.Name){
        throw 'DHCP-client reply blocking on the dedicated interface was not verified.'
    }
    if($adapter.Status -eq 'Up' -and @($after | Where-Object { $_.Dhcp -ne 'Disabled' }).Count){
        throw 'Connected downstream static/DHCP configuration is not ready.'
    }
    if(-not (Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0' | Where-Object InterfaceAlias -eq 'Wi-Fi 2')){
        throw 'Wi-Fi default route was not found after applying the guard.'
    }
    if(@(Get-NetIPInterface -InterfaceIndex $adapter.ifIndex -PolicyStore PersistentStore | Where-Object { $_.IgnoreDefaultRoutes -ne 'Enabled' -or $_.RouterDiscovery -ne 'Disabled' }).Count){
        throw 'Persistent cable route protections were not verified.'
    }
    @{status='guarded';adapter=$adapter.Name;sharing_enabled_by_script=$false;static_profile_pending_cable=($adapter.Status -ne 'Up');dhcp_reply_filter=$true;upstream='Wi-Fi 2';completed_utc=[DateTime]::UtcNow.ToString('o')} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'guard-result.json') -Encoding UTF8
}catch{
    @{status='failed';error=$_.Exception.Message;before_snapshot='retained';completed_utc=[DateTime]::UtcNow.ToString('o')} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $evidence 'guard-result.json') -Encoding UTF8
    throw
}
