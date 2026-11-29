$ErrorActionPreference = 'Stop'
[xml]$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'AndroidManifest.xml')
if ($manifest.manifest.package -ne 'online.tdklab.ascend.dev') { throw 'Unexpected install package.' }
$permissions = @($manifest.manifest.'uses-permission' | ForEach-Object { $_.GetAttribute('name','http://schemas.android.com/apk/res/android') })
if ($permissions.Count -ne 3 -or @($permissions | Where-Object { $_ -notin @('android.permission.INTERNET','android.permission.RECORD_AUDIO','android.permission.MODIFY_AUDIO_SETTINGS') }).Count) { throw 'Unexpected phone permissions requested.' }
if ($manifest.manifest.application.GetAttribute('allowBackup','http://schemas.android.com/apk/res/android') -ne 'false') { throw 'App sessions must not be backed up.' }
[xml]$network = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'res/xml/network_security_config.xml')
if ($network.'network-security-config'.'base-config'.cleartextTrafficPermitted -ne 'false') { throw 'Global HTTP access must remain disabled.' }
$domains = @($network.SelectNodes('//domain'))
if ($domains.Count -ne 1 -or $domains[0].InnerText -ne '127.0.0.1') { throw 'Only the ADB loopback origin may use HTTP.' }
$source = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'src/online/tdklab/ascend/dev/MainActivity.java')
if ($source -match 'addJavascriptInterface|setAllowFileAccess\(true\)|setWebContentsDebuggingEnabled\(true\)') { throw 'Unexpected native bridge, file access or WebView debugging.' }
Write-Output 'Android shell boundary checks passed.'
