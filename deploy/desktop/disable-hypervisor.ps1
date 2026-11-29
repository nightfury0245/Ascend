# Operator-authorized desktop-only removal. No reboot, VM deletion, BitLocker suspension or OLE changes.
param([switch]$ResumePrepared,[int]$StopPreflightProcessId=0)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'ALKETRON_PC') {throw 'Desktop-only operation. Never disable virtualization on OLE.'}
. (Join-Path $PSScriptRoot 'config-read.ps1')
$repoRoot=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$evidence=Join-Path $repoRoot 'output/rca/2026-11-14/hyperv-removal'
New-Item -ItemType Directory -Force $evidence | Out-Null
$resultFile=Join-Path $evidence 'result.json'
if((Test-Path (Join-Path $evidence 'features-before.json')) -and -not $ResumePrepared) {throw 'A prior mitigation backup already exists. Review its recorded outcome instead of overwriting rollback evidence.'}
if($ResumePrepared) {
    $prior=Get-Content $resultFile -Raw | ConvertFrom-Json
    if($prior.status -notin @('preflight','stopped_for_review')) {throw 'The prepared operation is not in a resumable preflight state.'}
    if($StopPreflightProcessId) {
        $old=Get-CimInstance Win32_Process -Filter ('ProcessId='+$StopPreflightProcessId)
        if($old -and $old.Name -eq 'powershell.exe' -and $old.CommandLine -like ('*'+$PSCommandPath+'*')) {Stop-Process -Id $old.ProcessId -Force}
        elseif($old) {throw 'The requested preflight process does not match this script.'}
    }
}
$status=@{status='preflight';changed=@();reboot_initiated=$false}
function Save-State {$status | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $resultFile -Encoding UTF8}
Save-State
try {
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    $principal=New-Object Security.Principal.WindowsPrincipal($identity)
    if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {throw 'Run this script through the operator-approved administrator elevation.'}
    $features=@('Microsoft-Hyper-V-All','Microsoft-Hyper-V-Hypervisor','VirtualMachinePlatform','HypervisorPlatform','Containers-DisposableClientVM')
    if($ResumePrepared) {$before=Get-Content (Join-Path $evidence 'features-before.json') -Raw | ConvertFrom-Json}
    else {
        $before=@(Get-WindowsOptionalFeature -Online | Where-Object FeatureName -in $features | Select-Object FeatureName,@{n='State';e={$_.State.ToString()}})
        $before | ConvertTo-Json | Set-Content (Join-Path $evidence 'features-before.json') -Encoding UTF8
    }
    $vms=@(Get-CimInstance -Namespace root/virtualization/v2 -ClassName Msvm_ComputerSystem -ErrorAction SilentlyContinue | Where-Object Caption -eq 'Virtual Machine' | Select-Object ElementName,EnabledState)
    $vms | ConvertTo-Json | Set-Content (Join-Path $evidence 'vms-preserved.json') -Encoding UTF8
    if($vms | Where-Object EnabledState -ne 3) {throw 'A desktop virtual machine is not stopped; review it before removing its host feature.'}
    $bcd=& bcdedit.exe /enum '{current}'
    if($LASTEXITCODE -ne 0) {throw 'Cannot read the current boot entry'}
    if(-not $ResumePrepared) {
        $bcd | Set-Content (Join-Path $evidence 'bcd-before.txt') -Encoding UTF8
        & bcdedit.exe /export (Join-Path $evidence 'bcd-before.bak') | Out-Null
        if($LASTEXITCODE -ne 0) {throw 'BCD backup failed'}
    }
    $dg='HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard'
    $hvci=$dg+'\Scenarios\HypervisorEnforcedCodeIntegrity'
    if($ResumePrepared) {
        $registry=Get-Content (Join-Path $evidence 'registry-before.json') -Raw | ConvertFrom-Json
        foreach($item in $registry) {
            if($item.path -isnot [string] -or $item.name -isnot [string]) {throw 'Invalid saved registry snapshot shape.'}
            $current=Read-OptionalConfig -Path $item.path -Name $item.name
            if($current -ne $item.value) {throw 'A virtualization setting changed after the saved preflight. Review before resuming.'}
        }
    } else {
        $registry=@()
        foreach($item in @(@{path=$dg;name='EnableVirtualizationBasedSecurity'},@{path=$hvci;name='Enabled'})) {
            $value=Read-OptionalConfig -Path $item.path -Name $item.name
            $registry+=@{path=$item.path;name=$item.name;exists=($null -ne $value);value=$value}
        }
        $registry | ConvertTo-Json | Set-Content (Join-Path $evidence 'registry-before.json') -Encoding UTF8
    }
    $dockerRun=Read-OptionalConfig -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'Docker Desktop'
    if(-not $ResumePrepared) {@{exists=($null -ne $dockerRun);value=$dockerRun} | ConvertTo-Json | Set-Content (Join-Path $evidence 'docker-startup-before.json') -Encoding UTF8}
    $taskName='Ascend Desktop Standby'
    if((-not $ResumePrepared) -and (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue)) {Export-ScheduledTask -TaskName $taskName | Set-Content (Join-Path $evidence 'standby-task-before.xml') -Encoding UTF8}
    $action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+(Join-Path $PSScriptRoot 'standby.ps1')+'"')
    $trigger=New-ScheduledTaskTrigger -AtLogOn -User $identity.Name
    $trigger.Delay='PT30S'
    $taskPrincipal=New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
    $settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([timespan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $taskPrincipal -Settings $settings -Force | Out-Null
    Start-ScheduledTask -TaskName $taskName
    $status.standby_task=$taskName
    $status.changed+=@('normal-user logon standby supervisor registered and started')
    $status.status='bitlocker_preflight';Save-State
    $volumeLog=Join-Path $evidence 'bitlocker-status.txt'
    $volumeProcess=Start-Process -FilePath (Join-Path $env:WINDIR 'System32/manage-bde.exe') -ArgumentList @('-status',$env:SystemDrive) -WindowStyle Hidden -PassThru -RedirectStandardOutput $volumeLog -RedirectStandardError (Join-Path $evidence 'bitlocker-stderr.txt')
    $volumeHandle=$volumeProcess.Handle # Retain the native handle so Windows PowerShell 5 can read the exit code.
    if(-not $volumeProcess.WaitForExit(20000)) {$volumeProcess.Kill();throw 'BitLocker status query timed out. No hypervisor changes were applied.'}
    $volumeText=Get-Content -LiteralPath $volumeLog -Raw
    if($volumeProcess.ExitCode -ne 0 -or $volumeText -notmatch '(?im)^\s*Protection Status:\s+Protection Off\s*$') {throw 'BitLocker protection could not be confirmed off. Hypervisor changes were not applied; review recovery handling first.'}
    $status.bitlocker=@{protection='Off';native_status_verified=$true}
    $status.status='applying';Save-State
    if((Read-OptionalConfig -Path $hvci -Name Locked) -eq 1 -or (Read-OptionalConfig -Path $dg -Name Locked) -eq 1) {throw 'UEFI-locked virtualization security requires manual review; no lock bypass was attempted.'}
    foreach($item in $registry) {
        if(-not (Test-Path -LiteralPath $item.path)) {New-Item -Path $item.path -Force | Out-Null}
        New-ItemProperty -LiteralPath $item.path -Name $item.name -PropertyType DWord -Value 0 -Force | Out-Null
        $status.changed+=@($item.name+'=0')
    }
    & bcdedit.exe /set '{current}' hypervisorlaunchtype Off | Out-Null
    if($LASTEXITCODE -ne 0) {throw 'Boot hypervisor setting failed; do not disable Secure Boot to bypass it.'}
    $status.changed+=@('hypervisorlaunchtype Off')
    foreach($feature in $before | Where-Object State -eq 'Enabled') {
        $state=Get-WindowsOptionalFeature -Online -FeatureName $feature.FeatureName
        if($state.State.ToString() -eq 'Enabled') {
            Disable-WindowsOptionalFeature -Online -FeatureName $feature.FeatureName -NoRestart | Out-Null
            $status.changed+=@('disabled '+$feature.FeatureName)
            Save-State
        }
    }
    if($null -ne $dockerRun) {Remove-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'Docker Desktop';$status.changed+=@('desktop Docker autorun removed; data preserved')}
    $status.features_after=@(Get-WindowsOptionalFeature -Online | Where-Object FeatureName -in $features | Select-Object FeatureName,@{n='State';e={$_.State.ToString()}})
    $status.hypervisor_still_running=(Get-CimInstance Win32_ComputerSystem).HypervisorPresent
    $status.status='configured_reboot_required'
    $status.reboot_required=$true
    Save-State
} catch {$status.status='stopped_for_review';$status.reason=$_.Exception.Message;Save-State;exit 1}
