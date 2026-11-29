$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'OLE'){throw 'Run only on OLE'}
$root='C:\Users\Oleve\AscendPublic'
Set-Location $root
$compose=@('compose','--env-file',(Join-Path $root '.env'),'-f',(Join-Path $root 'compose.ole.yml'))
function Invoke-Docker([string[]]$DockerArguments){
    $beforePreference=$ErrorActionPreference
    try{$ErrorActionPreference='Continue'; & docker @DockerArguments; $nativeCode=$LASTEXITCODE}
    finally{$ErrorActionPreference=$beforePreference}
    if($nativeCode -ne 0){throw ('Docker command failed: exit '+$nativeCode)}
}
$rule='Ascend-Public-mTLS'
if(-not (Get-NetIPAddress -AddressFamily IPv4 -IPAddress '192.168.1.7' -ErrorAction SilentlyContinue)){throw 'Expected OLE address unavailable'}
if(-not (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue)){
    New-NetFirewallRule -Name $rule -DisplayName 'Ascend public API: Alpha mTLS only' -Direction Inbound -Action Allow -Protocol TCP -LocalAddress 192.168.1.7 -LocalPort 18443 -RemoteAddress @('192.168.1.2','192.168.1.171') -Profile Any | Out-Null
}
Invoke-Docker -DockerArguments ($compose+@('config','--quiet'))
Invoke-Docker -DockerArguments ($compose+@('up','-d','--wait','--wait-timeout','120'))
Invoke-Docker -DockerArguments ($compose+@('exec','-T','db','psql','-U','player','-d','player','-Atc','SELECT version_num FROM alembic_version'))
Invoke-Docker -DockerArguments ($compose+@('exec','-T','backup','/backup.sh'))
Invoke-Docker -DockerArguments ($compose+@('exec','-T','db','pg_dump','-U','player','-d','player','-Fc','-f','/tmp/prepublish.dump'))
$scratch='public_restorecheck_'+[DateTime]::UtcNow.ToString('yyyyMMddHHmmss')
Invoke-Docker -DockerArguments ($compose+@('exec','-T','db','createdb','-U','player',$scratch))
try{
    Invoke-Docker -DockerArguments ($compose+@('exec','-T','db','pg_restore','-U','player','-d',$scratch,'--exit-on-error','/tmp/prepublish.dump'))
    Invoke-Docker -DockerArguments ($compose+@('exec','-T','db','psql','-U','player','-d',$scratch,'-Atc','SELECT version_num FROM alembic_version'))
}finally{
    Invoke-Docker -DockerArguments ($compose+@('exec','-T','db','dropdb','-U','player',$scratch))
}
@{status='private_backend_ready';project='ascend-public';restore_check_passed=$true;checked_utc=[DateTime]::UtcNow.ToString('o')} |
    ConvertTo-Json | Set-Content (Join-Path $root 'deployment-state.json') -Encoding UTF8
