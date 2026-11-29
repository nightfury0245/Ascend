param(
    [string]$SdkRoot = "$env:LOCALAPPDATA\Android\Sdk",
    [string]$JdkRoot = 'C:\Program Files\Android\openjdk\jdk-21.0.8',
    [string]$BuildToolsVersion = '35.0.0'
)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'check.ps1')
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$out = Join-Path $repo 'output/android'
$build = Join-Path $out ('build-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$tools = Join-Path $SdkRoot ('build-tools/' + $BuildToolsVersion)
$android = Join-Path $SdkRoot 'platforms/android-35/android.jar'
$java = Join-Path $JdkRoot 'bin/java.exe'
$javac = Join-Path $JdkRoot 'bin/javac.exe'
$keytool = Join-Path $JdkRoot 'bin/keytool.exe'
foreach ($file in @($java,$javac,$keytool,$android,(Join-Path $tools 'aapt.exe'),(Join-Path $tools 'zipalign.exe'),(Join-Path $tools 'lib/d8.jar'),(Join-Path $tools 'lib/apksigner.jar'))) {
    if (-not (Test-Path -LiteralPath $file)) { throw "Required Android build tool missing: $file" }
}
New-Item -ItemType Directory -Force -Path $build,(Join-Path $build 'classes'),(Join-Path $build 'dex') | Out-Null
function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Android build command failed: $Program (exit $LASTEXITCODE)" }
}
$unsigned = Join-Path $build 'unsigned.apk'
Invoke-Checked (Join-Path $tools 'aapt.exe') @('package','-f','-M',(Join-Path $PSScriptRoot 'AndroidManifest.xml'),'-S',(Join-Path $PSScriptRoot 'res'),'-I',$android,'-F',$unsigned)
$sources = @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'src') -Recurse -Filter '*.java' | ForEach-Object FullName)
Invoke-Checked $javac (@('-encoding','UTF-8','-source','8','-target','8','-classpath',$android,'-d',(Join-Path $build 'classes')) + $sources)
$classes = @(Get-ChildItem -LiteralPath (Join-Path $build 'classes') -Recurse -Filter '*.class' | ForEach-Object FullName)
Invoke-Checked $java (@('-cp',(Join-Path $tools 'lib/d8.jar'),'com.android.tools.r8.D8','--release','--min-api','26','--lib',$android,'--output',(Join-Path $build 'dex')) + $classes)
Add-Type -AssemblyName System.IO.Compression,System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::Open($unsigned, [System.IO.Compression.ZipArchiveMode]::Update)
try {
    foreach ($dex in Get-ChildItem -LiteralPath (Join-Path $build 'dex') -Filter '*.dex') {
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $dex.FullName, $dex.Name) | Out-Null
    }
} finally { $zip.Dispose() }
$aligned = Join-Path $build 'aligned.apk'
Invoke-Checked (Join-Path $tools 'zipalign.exe') @('-f','4',$unsigned,$aligned)
# Local debug identity is retained across builds for adb install -r; never use for a production release.
$key = Join-Path $out 'ascend-debug.keystore'
if (-not (Test-Path -LiteralPath $key)) {
    Invoke-Checked $keytool @('-genkeypair','-keystore',$key,'-storepass','android','-keypass','android','-alias','androiddebugkey','-dname','CN=Android Debug,O=Ascend,C=IN','-keyalg','RSA','-keysize','2048','-validity','10000','-storetype','JKS')
}
$apk = Join-Path $out 'ascend-ole-debug.apk'
Invoke-Checked $java @('-jar',(Join-Path $tools 'lib/apksigner.jar'),'sign','--ks',$key,'--ks-key-alias','androiddebugkey','--ks-pass','pass:android','--key-pass','pass:android','--out',$apk,$aligned)
Invoke-Checked $java @('-jar',(Join-Path $tools 'lib/apksigner.jar'),'verify','--verbose',$apk)
Get-FileHash -LiteralPath $apk -Algorithm SHA256
