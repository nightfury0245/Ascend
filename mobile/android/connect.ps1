param(
    [ValidateSet('192.168.1.3','192.168.1.10')][string[]]$DeviceAddress = @('192.168.1.3','192.168.1.10'),
    [switch]$Install
)
$ErrorActionPreference = 'Stop'
$adb = (Get-Command adb -ErrorAction Stop).Source
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$apk = Join-Path $repo 'output/android/ascend-ole-debug.apk'
if ($Install -and -not (Test-Path -LiteralPath $apk)) { throw 'Build the APK with mobile/android/build.ps1 first.' }
$ready = Invoke-RestMethod 'http://127.0.0.1:18080/api/v1/ready' -TimeoutSec 10
if ($ready.status -ne 'ready') { throw 'OLE forwarding is not ready; check the desktop standby supervisor.' }
& $adb start-server
if ($LASTEXITCODE -ne 0) { throw 'ADB server could not start.' }
$discovery = & $adb mdns services
$connected = & $adb devices
$count = 0
foreach ($address in $DeviceAddress) {
    # Wireless ports rotate. Use this paired phone's advertised TLS connection port; never guess a pairing port.
    $pattern = [regex]::Escape($address) + ':\d+'
    $advertised = $discovery | Where-Object { $_ -match '_adb-tls-connect\._tcp' -and $_ -match $pattern } | Select-Object -First 1
    $existing = $connected | Where-Object { $_ -match ('^' + $pattern + '\s+device\b') } | Select-Object -First 1
    $endpoint = if ($advertised) { [regex]::Match($advertised, $pattern).Value } elseif ($existing) { [regex]::Match($existing, $pattern).Value } else { $null }
    if (-not $endpoint) { Write-Warning "Phone $address is not advertising. Unlock it and enable wireless debugging on the same Wi-Fi."; continue }
    & $adb connect $endpoint
    $state = & $adb -s $endpoint get-state
    if ($LASTEXITCODE -ne 0 -or $state -ne 'device') { Write-Warning "Phone $address needs wireless debugging pairing/approval."; continue }
    & $adb -s $endpoint reverse tcp:18080 tcp:18080
    if ($LASTEXITCODE -ne 0) { throw "Could not forward OLE to $address." }
    if ($Install) {
        & $adb -s $endpoint install -r $apk
        if ($LASTEXITCODE -ne 0) { throw "Installation failed on $address. Existing app data was not cleared." }
    }
    & $adb -s $endpoint shell am start -W -n online.tdklab.ascend.dev/.MainActivity
    if ($LASTEXITCODE -ne 0) { throw "Could not launch Ascend on $address." }
    $count++
}
if ($count -eq 0) { throw 'No requested phone connected.' }
Write-Output "Ascend connected on $count of $($DeviceAddress.Count) requested phone(s)."
