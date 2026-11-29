$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'OLE'){throw 'Run only on OLE'}
Set-Location 'C:\Users\Oleve\AscendPublic'
$members=@(& tar.exe -tf path-release.tar)
if($LASTEXITCODE -ne 0 -or @($members | Where-Object {$_ -notmatch '^build-(backend|web)/' -or $_ -match '(^|/)\.\.(/|$)'}).Count){throw 'Unexpected release archive paths'}
& tar.exe -xf path-release.tar
if($LASTEXITCODE -ne 0){throw 'Release extraction failed'}
$sources=Get-Content -Raw source-image-manifest.json | ConvertFrom-Json
function Run-Docker([string[]]$DockerArguments){
    $saved=$ErrorActionPreference
    try{$ErrorActionPreference='Continue'; & docker @DockerArguments; $code=$LASTEXITCODE}
    finally{$ErrorActionPreference=$saved}
    if($code -ne 0){throw ('Docker exited '+$code)}
}
Run-Docker -DockerArguments @('image','tag',$sources[0].Image,'ascend-public-base-backend:20261116')
Run-Docker -DockerArguments @('image','tag',$sources[1].Image,'ascend-public-base-web:20261116')
Run-Docker -DockerArguments @('--config','C:\Users\Oleve\.docker-anon','build','--pull=false','-t','ascend-public-backend:20261116','build-backend')
Run-Docker -DockerArguments @('--config','C:\Users\Oleve\.docker-anon','build','--pull=false','-t','ascend-public-web:20261116','build-web')
Run-Docker -DockerArguments @('compose','--env-file','.env','-f','compose.ole.yml','config','--quiet')
Run-Docker -DockerArguments @('compose','--env-file','.env','-f','compose.ole.yml','up','-d','--wait','--wait-timeout','120')
Run-Docker -DockerArguments @('image','save','-o','images/public-web.tar','ascend-public-web:20261116')
docker inspect --format '{{.Name}} {{.Id}} {{.Image}}' ascend-public-backend-1 ascend-public-api-1 |
    Set-Content path-release-images.txt -Encoding UTF8
if($LASTEXITCODE -ne 0){throw 'Release manifest failed'}
