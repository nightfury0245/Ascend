# Run only on OLE. Uses new project/volume/secrets, preserving all existing stacks.
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'OLE'){throw 'Backend deployment belongs only on OLE'}
$root='C:\Users\Oleve\AscendPublic'
if(Test-Path -LiteralPath (Join-Path $root '.env')){throw 'Existing public configuration: inspect, do not regenerate secrets'}
New-Item -ItemType Directory -Force -Path $root,(Join-Path $root 'secrets'),(Join-Path $root 'backups'),(Join-Path $root 'images') | Out-Null
$owner=[Security.Principal.WindowsIdentity]::GetCurrent().Name
& icacls.exe $root /inheritance:r /grant:r ($owner+':(OI)(CI)(F)') | Out-Null
if($LASTEXITCODE -ne 0){throw 'Private directory ACL failed'}
$all=(docker inspect player-system-backend-1 player-system-web-1 player-system-backup-1 | Out-String) | ConvertFrom-Json
if($LASTEXITCODE -ne 0 -or $all.Count -ne 3){throw 'Known release containers unavailable'}
$envMap=@{}
foreach($entry in $all[0].Config.Env){$pair=$entry -split '=',2; $envMap[$pair[0]]=$pair[1]}
$audio=$envMap['AUDIO_WORKER_KEY']; $ai=$envMap['AI_API_KEY']
if(-not $audio){throw 'Existing private audio credential unavailable'}
foreach($value in @($audio,$ai)){if($value -and $value -notmatch '^[A-Za-z0-9_./+=:-]+$'){throw 'Credential needs reviewed dotenv escaping'}}
function New-Secret {
    $bytes=New-Object byte[] 32
    $rng=[Security.Cryptography.RandomNumberGenerator]::Create()
    try{$rng.GetBytes($bytes)}finally{$rng.Dispose()}
    return (($bytes | ForEach-Object {$_.ToString('x2')}) -join '')
}
$lines=@(('POSTGRES_PASSWORD='+(New-Secret)),('JWT_SECRET='+(New-Secret)),('AUDIO_WORKER_KEY='+$audio),('AI_API_KEY='+$ai))
if($lines.Count -ne 4 -or @($lines | Where-Object {$_ -match '[\r\n]'}).Count){throw 'Private dotenv shape invalid'}
[IO.File]::WriteAllLines((Join-Path $root '.env'),$lines,(New-Object Text.UTF8Encoding($false)))
$tags=@('ascend-public-backend:20261116','ascend-public-web:20261116','ascend-public-backup:20261116')
for($i=0;$i -lt 3;$i++){
    docker image tag $all[$i].Image $tags[$i]
    if($LASTEXITCODE -ne 0){throw 'Public release tagging failed'}
}
$all | Select-Object Name,Id,Image | ConvertTo-Json | Set-Content (Join-Path $root 'source-image-manifest.json') -Encoding UTF8
docker image save -o (Join-Path $root 'images/public-web.tar') $tags[1]
if($LASTEXITCODE -ne 0){throw 'Web image export failed'}
'OLE public project prepared; independent credentials and release image tags saved privately.'
