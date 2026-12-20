# Normal-user supervisor: one Strata instance and private OLE forwarding. No database/Docker deployment here.
param([switch]$CheckOnly)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'ALKETRON_PC') {throw 'This supervisor belongs only on the Strata desktop.'}
$repoRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$stateRoot=Join-Path $repoRoot 'output/runtime/desktop'
New-Item -ItemType Directory -Force $stateRoot | Out-Null
$stateFile=Join-Path $stateRoot 'status.json'
$ssh=Join-Path $env:WINDIR 'System32/OpenSSH/ssh.exe'
$python='J:\model\Strata\.venv\Scripts\python.exe'
$server='J:\model\Strata\serve\server.py'
$config='J:\model\Strata\strata-iq3_s.json'
$key='E:\Local_LLM\infrastructure\ssh\laptop_worker_ed25519'
$knownHosts='E:\Local_LLM\infrastructure\ssh\known_hosts'
# guests on the home Wi-Fi reach Strata only through this key-checked gate (system Python: its Private-profile firewall rule)
$gatePython='C:\Program Files\Python312\python.exe'
$gateKeys=Join-Path $stateRoot 'friend-keys.txt'
$phoneLink=Join-Path $repoRoot 'mobile/android/phone_link.py'
foreach($file in @($ssh,$python,$server,$config,$key,$knownHosts)) {if(-not (Test-Path -LiteralPath $file)) {throw ('Required runtime file missing: '+$file)}}
function Read-ModelHealth {
    try { $health=Invoke-RestMethod 'http://127.0.0.1:8080/health' -TimeoutSec 3; if($health.service -eq 'strata') {return @{available=$true;loaded=[bool]$health.loaded;model=$health.model}} } catch {}
    return @{available=$false;loaded=$false;model=$null}
}
if($CheckOnly) {
    @{model=(Read-ModelHealth);free_ram_gib=[Math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,2);
      required_files_present=$true;host='desktop';hypervisor_present=(Get-CimInstance Win32_ComputerSystem).HypervisorPresent} | ConvertTo-Json -Depth 4
    exit 0
}
$created=$false
$mutex=New-Object System.Threading.Mutex($true,'Local\AscendDesktopStandby',[ref]$created)
if(-not $created) {$mutex.Dispose();exit 0}
$tunnel=$null
$gate=$null
$phones=$null
$lastPhonesStart=[datetime]::MinValue
$lastGateStart=[datetime]::MinValue
$model=$null
$lastModelStart=[datetime]::MinValue
$lastTunnelStart=[datetime]::MinValue
$lastState=''
try {
    while($true) {
        $now=Get-Date
        $free=[Math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,2)
        $health=Read-ModelHealth
        $modelState=if($health.loaded){'ready'}elseif($health.available){'idle_unloaded'}else{'offline'}
        if(-not $health.available) {
            $portBusy=[bool](Get-NetTCPConnection -State Listen -LocalPort 8080 -ErrorAction SilentlyContinue)
            if($model -and -not $model.HasExited) {$modelState='starting_or_busy'}
            elseif($portBusy) {$modelState='port_8080_occupied_not_replaced'}
            elseif(Test-Path -LiteralPath (Join-Path $stateRoot 'pause-model')) {$modelState='paused'}  # delete the file to resume
            elseif(($now-$lastModelStart).TotalSeconds -ge 300) {
                $lastModelStart=$now
                # on demand: the server starts empty, the first request loads the model (~1 min), 15 idle minutes unload it,
                # and a load is refused (503) while another program holds the GPU, e.g. a game
                $model=Start-Process -FilePath $python -ArgumentList @($server,'--engine','strata','--config',$config,'--port','8080','--lazy','--idle-unload','900','--min-free-vram-mib','9000') -WorkingDirectory 'J:\model\Strata' -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $stateRoot 'strata-stdout.log') -RedirectStandardError (Join-Path $stateRoot 'strata-stderr.log')
                $modelState='starting'
            }
        }
        if(((-not $tunnel) -or $tunnel.HasExited) -and ($now-$lastTunnelStart).TotalSeconds -ge 30) {
            $lastTunnelStart=$now
            $arguments=@('-N','-i',$key,'-o','BatchMode=yes','-o','PasswordAuthentication=no','-o','IdentitiesOnly=yes',
                '-o','StrictHostKeyChecking=yes','-o',('UserKnownHostsFile='+$knownHosts),'-o','ConnectTimeout=8',
                '-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=30','-o','ServerAliveCountMax=3',
                '-L','127.0.0.1:18080:127.0.0.1:8080','-L','127.0.0.1:18082:127.0.0.1:8082',
                '-L','127.0.0.1:18083:127.0.0.1:8083','-R','127.0.0.1:18090:127.0.0.1:8080','Oleve@192.168.1.7')
            $tunnel=Start-Process -FilePath $ssh -ArgumentList $arguments -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $stateRoot 'ssh-stderr.log')
        }
        if((Test-Path -LiteralPath $gateKeys) -and ((-not $gate) -or $gate.HasExited) -and ($now-$lastGateStart).TotalSeconds -ge 30) {
            $lastGateStart=$now
            $gate=Start-Process -FilePath $gatePython -ArgumentList @((Join-Path $PSScriptRoot 'strata_gate.py'),$gateKeys,'--port','8091') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $stateRoot 'gate.log') -RedirectStandardError (Join-Path $stateRoot 'gate-stderr.log')
        }
        if(((-not $phones) -or $phones.HasExited) -and ($now-$lastPhonesStart).TotalSeconds -ge 60) {  # keeps the paired phones linked to Ascend
            $lastPhonesStart=$now
            $phones=Start-Process -FilePath $gatePython -ArgumentList @($phoneLink) -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $stateRoot 'phone-link.log') -RedirectStandardError (Join-Path $stateRoot 'phone-link-stderr.log')
        }
        $tunnelUp=[bool]($tunnel -and -not $tunnel.HasExited)
        $status=@{observed_at=$now.ToString('o');model_state=$modelState;model_loaded=$health.loaded;model=$health.model;
            free_ram_gib=$free;tunnel_process_running=$tunnelUp;gate_running=[bool]($gate -and -not $gate.HasExited);phone_link_running=[bool]($phones -and -not $phones.HasExited);supervisor_pid=$PID;model_launcher_pid=if($model){$model.Id}else{$null};
            hypervisor_present=(Get-CimInstance Win32_ComputerSystem).HypervisorPresent;restart_backoff_seconds=300;
            note='Process liveness is not endpoint readiness; use the OLE/backend probes to verify the full path.'}
        $status | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $stateFile -Encoding UTF8
        $change=$modelState+'|'+$tunnelUp
        if($change -ne $lastState) {Add-Content -LiteralPath (Join-Path $stateRoot 'supervisor.log') -Value ($now.ToString('o')+' '+$change);$lastState=$change}
        Start-Sleep -Seconds 20
    }
} finally { $mutex.ReleaseMutex();$mutex.Dispose() }
