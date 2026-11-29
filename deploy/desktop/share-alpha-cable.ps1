# Dedicated physical-cable NAT. No ICS, bridge, public port mapping or Hyper-V changes.
$ErrorActionPreference='Stop'
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repo 'output/runtime/network-sharing'
$natName='Ascend-Alpha-Cable'
$peerIp='192.168.137.2'
$peerMac='B4-B6-86-91-E4-38'
$createdNat=$false
$createdNeighbor=$false
$changedForwarding=$false
New-Item -ItemType Directory -Force $evidence | Out-Null
try{
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    if(-not ([Security.Principal.WindowsPrincipal]$identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Administrator access required'}
    $adapter=Get-NetAdapter -Name 'Ethernet 3'
    $wifi=Get-NetAdapter -Name 'Wi-Fi 2'
    if($adapter.MacAddress -ne 'FC-9D-05-93-04-14' -or $adapter.Status -ne 'Up' -or $wifi.Status -ne 'Up'){throw 'Expected cable/upstream unavailable'}
    $defaults=@(Get-NetRoute -AddressFamily IPv4 -DestinationPrefix '0.0.0.0/0')
    if($defaults.Count -ne 1 -or $defaults[0].InterfaceIndex -ne $wifi.ifIndex){throw 'Wi-Fi must be the sole IPv4 default route'}
    $external=@(Get-NetIPAddress -InterfaceIndex $wifi.ifIndex -AddressFamily IPv4 | Where-Object AddressState -eq 'Preferred')
    if($external.Count -ne 1){throw 'Wi-Fi IPv4 not unique'}
    $allNat=@(Get-NetNat)
    if(@($allNat | Where-Object Name -ne $natName).Count){throw 'Existing NAT must be reviewed; no second prefix will be created'}
    $existingNat=Get-NetNat -Name $natName -ErrorAction SilentlyContinue
    if($existingNat -and ($existingNat.InternalIPInterfaceAddressPrefix -ne '192.168.137.0/30' -or $existingNat.ExternalIPInterfaceAddressPrefix)){throw 'Existing named NAT differs; refusing replacement'}
    $share=New-Object -ComObject HNetCfg.HNetShare
    foreach($connection in $share.EnumEveryConnection()){
        if($share.INetSharingConfigurationForINetConnection.Invoke($connection).SharingEnabled){throw 'ICS already enabled; do not combine sharing mechanisms'}
    }
    $neighbor=Get-NetNeighbor -InterfaceIndex $adapter.ifIndex -IPAddress $peerIp -ErrorAction SilentlyContinue
    if($neighbor -and $neighbor.LinkLayerAddress -notin @($peerMac,'00-00-00-00-00-00')){throw 'Peer address belongs to another MAC'}
    if($neighbor -and $neighbor.State -eq 'Permanent' -and $neighbor.LinkLayerAddress -ne $peerMac){throw 'Different permanent peer binding exists'}
    $beforeForwarding=(Get-NetIPInterface -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4).Forwarding
    @{created_utc=[DateTime]::UtcNow.ToString('o');nat=@($allNat|Select-Object Name,InternalIPInterfaceAddressPrefix,ExternalIPInterfaceAddressPrefix);
        forwarding=[string]$beforeForwarding;addresses=@(Get-NetIPAddress -InterfaceIndex $adapter.ifIndex|Select-Object IPAddress,PrefixLength);
        neighbors=@($neighbor|Select-Object IPAddress,LinkLayerAddress,State)} | ConvertTo-Json -Depth 5 |
        Set-Content (Join-Path $evidence ('before-nat-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'.json')) -Encoding UTF8
    & (Join-Path $PSScriptRoot 'guard-downstream.ps1') -Action Guard -PrefixLength 30
    if(-not $neighbor -or $neighbor.State -ne 'Permanent'){
        if($neighbor){$neighbor | Remove-NetNeighbor -Confirm:$false}
        & "$env:WINDIR\System32\netsh.exe" interface ipv4 add neighbors ('interface='+$adapter.ifIndex) ('address='+$peerIp) ('neighbor='+$peerMac) store=persistent | Out-Null
        if($LASTEXITCODE -ne 0){throw 'Persistent neighbor creation failed'}
        $createdNeighbor=$true
    }
    Set-NetIPInterface -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4 -Forwarding Enabled
    $changedForwarding=($beforeForwarding -ne 'Enabled')
    if(-not $existingNat){
        # Windows client rejects combining internal and external prefixes. The
        # guarded cable has no default route; the only upstream is Wi-Fi.
        New-NetNat -Name $natName -InternalIPInterfaceAddressPrefix '192.168.137.0/30' | Out-Null
        $createdNat=$true
    }
    $activeNeighbor=Get-NetNeighbor -InterfaceIndex $adapter.ifIndex -IPAddress $peerIp -PolicyStore ActiveStore
    $persistentNeighbor=(& "$env:WINDIR\System32\netsh.exe" interface ipv4 show neighbors ('interface='+$adapter.ifIndex) ('address='+$peerIp) store=persistent | Out-String)
    $persistentNeighbor | Set-Content (Join-Path $evidence 'alpha-neighbor-persistent.txt') -Encoding UTF8
    if($LASTEXITCODE -ne 0 -or $activeNeighbor.State -ne 'Permanent' -or $activeNeighbor.LinkLayerAddress -ne $peerMac -or $persistentNeighbor -notmatch [regex]::Escape($peerMac)){throw 'Active/persistent peer binding failed'}
    if((Get-NetIPAddress -InterfaceIndex $adapter.ifIndex -IPAddress '192.168.137.1').PrefixLength -ne 30){throw 'Point-to-point prefix failed'}
    if(@(Get-NetNatStaticMapping | Where-Object NatName -eq $natName).Count){throw 'Unexpected incoming NAT mappings'}
    if(@(Get-NetRoute -InterfaceIndex $adapter.ifIndex | Where-Object DestinationPrefix -in @('0.0.0.0/0','::/0')).Count){throw 'Cable supplied a default route'}
    @{status='desktop_gateway_configured';completed_utc=[DateTime]::UtcNow.ToString('o');nat=$natName;prefix='192.168.137.0/30';
        observed_wifi_address=$external[0].IPAddress;upstream='Wi-Fi 2 via sole IPv4 default route';peer_ip=$peerIp;peer_mac=$peerMac;binding='permanent_neighbor';linux_internet_verified=$false;
        limitation='IP/MAC binding is not cryptographic identity; spoofing both can bypass it. New upstream adapters require review.'} |
        ConvertTo-Json | Set-Content (Join-Path $evidence 'alpha-sharing-result.json') -Encoding UTF8
}catch{
    $failure=$_.Exception.Message
    if($createdNat){Remove-NetNat -Name $natName -Confirm:$false}
    if($changedForwarding){Set-NetIPInterface -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4 -Forwarding Disabled}
    if($createdNeighbor){
        & "$env:WINDIR\System32\netsh.exe" interface ipv4 delete neighbors ('interface='+$adapter.ifIndex) ('address='+$peerIp) store=persistent | Out-Null
        Remove-NetNeighbor -InterfaceIndex $adapter.ifIndex -IPAddress $peerIp -Confirm:$false -ErrorAction SilentlyContinue
    }
    @{status='failed';error=$failure;completed_utc=[DateTime]::UtcNow.ToString('o');created_nat_removed=$createdNat} |
        ConvertTo-Json | Set-Content (Join-Path $evidence 'alpha-sharing-result.json') -Encoding UTF8
    throw
}
