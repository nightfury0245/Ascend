# Run in OLE's signed-in user session: Docker's credential helper cannot use an SSH logon session.
param([string]$EvidenceDirectory = 'voice-evidence')
$ErrorActionPreference = 'Continue' # Windows PowerShell treats Docker's normal progress on stderr as an error.
$ProgressPreference = 'SilentlyContinue'
Set-Location -LiteralPath $PSScriptRoot
$evidence = Join-Path $PSScriptRoot $EvidenceDirectory
New-Item -ItemType Directory -Path $evidence -Force | Out-Null
$log = Join-Path $evidence 'build-and-tests.log'
$result = Join-Path $evidence 'build-and-tests-result.json'
@{status='running'; host='OLE'} | ConvertTo-Json | Set-Content -LiteralPath $result -Encoding UTF8
try {
    docker compose build backend web voice_worker *> $log
    if ($LASTEXITCODE -ne 0) { throw 'App image build failed' }
    docker build --target test -t ascend-backend-tests ../backend >> $log 2>&1
    if ($LASTEXITCODE -ne 0) { throw 'Test image build failed' }
    $exists = docker compose exec -T db psql -U player -d player -Atc "select 1 from pg_database where datname='player_test'"
    if ($exists -notcontains '1') {
        docker compose exec -T db createdb -U player player_test >> $log 2>&1
        if ($LASTEXITCODE -ne 0) { throw 'Dedicated test database creation failed' }
    }
    # Password stays inside the container. Pytest's destructive fixture is pointed only at player_test.
    $runner = "import os; from sqlalchemy.engine import URL; password=os.environ['POSTGRES_PASSWORD']; [os.environ.pop(k,None) for k in list(os.environ) if k.startswith(('AI_','VOICE_','TWILIO_','AUDIO_')) or k in ('JWT_SECRET','DATABASE_PASSWORD','ALLOW_REGISTRATION')]; u=URL.create('postgresql+psycopg',username='player',password=password,host='db',database='player_test'); os.environ['TEST_DATABASE_URL']=u.render_as_string(hide_password=False); import pytest; raise SystemExit(pytest.main(['-o','addopts=','-q','--tb=short','--show-capture=no']))"
    docker run --rm --network player-system_internal --env-file .env -e ENVIRONMENT=test ascend-backend-tests python -c $runner >> $log 2>&1
    if ($LASTEXITCODE -ne 0) { throw 'OLE backend tests failed; inspect build-and-tests.log' }
    @{status='passed'; host='OLE'; finished_utc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath $result -Encoding UTF8
} catch {
    @{status='failed'; reason=$_.Exception.Message; host='OLE'; finished_utc=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath $result -Encoding UTF8
    exit 1
}
