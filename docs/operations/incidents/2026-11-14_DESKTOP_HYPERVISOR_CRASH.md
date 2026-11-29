# Desktop reboot: confirmed hypervisor bugcheck

**ID:** `INC-20261114-DESKTOP-001` · **Investigated:** 2026-11-14, Asia/Kolkata  
**State:** dump analyzed; CPU-idle → Hyper-V failure path confirmed. The underlying OS/firmware/hardware defect remains unisolated. Operator requested root-cause analysis after leaving the two comparison sites open; later authorized an administrator elevation for diagnosis.

**Subsequent explicit operator decision:** remove the unneeded desktop hypervisor and restore app/AI standby. The [mitigation/startup record](../DESKTOP_STANDBY_AND_HYPERVISOR.md) documents applied configuration, the loss of virtualization-based protections, preserved VM data and required restart. This does not retroactively prove a defective component or a validated stability fix; postboot verification/observation remain pending.

## Finding

The desktop `ALKETRON_PC` restarted after a Windows bugcheck, **0x00020001, HYPERVISOR_ERROR**. This is not merely an inference from Kernel-Power 41: System event 1001 explicitly records the bugcheck and dump path. Microsoft's [definition](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/bug-check-0x20001--hypervisor-error) identifies a fatal error in the hypervisor and marks all four parameters reserved. Parameter values alone cannot responsibly identify a particular driver/CPU defect.

Windows booted at **16:30:20.500 IST on 14 November**. `CrashControl.AutoReboot=1` explains the automatic restart after the stop. No User32/System event 1074 planned-restart record was found in the 15:00–16:31 window. This supports a crash rather than a scheduled update restart; it does not prove which component caused the fatal condition.

The symbolized dump timestamps the crash at **16:30:05.167 IST**, after **2 days 11:56:55.614 uptime**. Its failure bucket is `0x20001_11_223f66_intelppm!HvRequestIdle`; current debugger analysis describes an unhandled exception in the hypervisor. The faulting context is the **System** process during processor-idle handling, rather than an Ascend application stack.

OLE did not reboot: last boot **12 November 02:15:28 IST**. All six comparison containers remain healthy/running. A/B backend/database containers have restart count 0 and OOMKilled false. Their persistent volumes are on OLE; the desktop hosted browser clients, Strata and private SSH forwards, not these databases or application containers.

## Evidence and timing

| Time IST, 14 November | Observation | Interpretation |
| --- | --- | --- |
| 15:28:48 / 15:28:56 | Kernel-Power 105: AC offline, then online; UPS reported near/full capacity | Separate power-source transition before the crash window; not proof of crash cause |
| 15:43:46 / 15:47:47 | AppCapture/BcastDVR service activation timeouts | Preceding warnings; no causal attribution established |
| 15:53:28 | Time quoted later by EventLog 6008 as previous unexpected shutdown | Do not treat as exact crash time: another System event exists at 15:56:47 |
| 15:56:47 | IsolatedUserMode secure trustlet stop, STATUS_SUCCESS | Last observed event in the queried preboot sequence, not itself a fault |
| 16:30:05.167 | Time in the analyzed minidump header | Confirmed crash time; supersedes treating EventLog 6008's 15:53 marker as exact |
| 16:30:20.500 | Kernel-General boot time | Confirmed next boot |
| 16:30:22 | volmgr 161 followed by 162 | An initial dump-generation failure followed by reported success; a minidump file exists |
| 16:30:23 | Kernel-Power 41 | BugcheckCode 131073 (= 0x20001), SleepInProgress 0, PowerButtonTimestamp 0, LongPowerButtonPressDetected false, WHEABootErrorCount 0 |
| 16:30:34 | WER-SystemErrorReporting 1001 | Explicit stop code/parameters and saved dump |
| 16:40:51 | Defender intelligence update reported successful | After reboot; not evidence of an update-triggered restart |

Bugcheck parameters: `0x11`, `0x223f66`, `0x1005`, `0xffffe70001005930`. Dump: `C:\Windows\Minidump\111426-14875-01.dmp`, 11,514,495 bytes, last written 16:30:32.805 IST. Copied-dump SHA256: `3348EC30DEBB7B491A199827564C2402AD65C21A12E863FFB94529CF35534BEE`. It is a kernel triage dump, not a full memory capture. CDB warns about an incomplete triage data-extension header and unavailable SMBIOS pages, but matching kernel/processor-driver PDBs load and resolve the failure stack. These limits constrain deeper hardware/firmware inference.

Windows Error Reporting events logged at 17:58 also refer to older July WATCHDOG/WHEA dump filenames. Those are queued historical reports, not proof of multiple new crashes today. Do not mix their report times with this incident's failure time.

## Host context

- Intel i9-14900K, MSI PRO Z790-P WIFI DDR4 (MS-7E06), BIOS 1.I0 dated 2026-08-19.
- Windows 11 Pro, reported version 26H2, build 26300.9974. Installed updates were reported on 11 November, not as an immediate planned-reboot event in this window. No claim is made here that those updates caused the crash.
- HypervisorPresent true; virtualization-based security status 2 (running), with memory-integrity/security services reported active. The Windows hypervisor can therefore remain active even with Docker hosting on OLE. This observation does not identify a defective VBS component.
- No Resource-Exhaustion-Detector 2004 event in the queried crash window, no WHEA-Logger event in the queried last seven days, and no nearby Display/storage fault in the inspected filtered System records. Absence of these records does not rule out hardware, firmware, driver or resource problems.
- Current free RAM after reboot is about 52 GiB of 64 GiB; this is not historical crash-time memory usage. The inspected old Strata log last changed at 02:27 and includes pinning/allocation fallback warnings; they are not temporally established as the trigger of the afternoon crash.
- At inspection, the six comparison containers together used about 272 MiB on OLE. This snapshot is not historical telemetry, but their zero restarts/OOM flags and OLE's continuous uptime contradict an OLE container crash/reboot explanation.
- Current processor microcode registry value decodes to **0x137**; this is an observation from the post-reboot host, not a recovered crash-time MSR. Windows High performance power policy still has processor idle enabled (`IDLEDISABLE=0` on AC/DC). A performance plan does not imply all C-state/idle transitions are disabled.

## Causal assessment

**Confirmed failure path:** the desktop's System idle thread enters Intel processor power management, asks Hyper-V to halt/idle a processor, then receives the hypervisor fatal-error/NMI path and bugchecks. Automatic restart then boots Windows again.

The matching-symbol call chain, read from the bottom toward the bugcheck:

```text
nt!KiIdleLoop
  → nt!PoIdle
  → nt!PpmIdleExecuteTransition
  → intelppm!AcpiCStateIdleExecute+0x23
  → intelppm!HvRequestIdle+0x2d
  → nt!HvlRequestProcessorHalt+0x26
  → nt!HvcallInitiateHypercall
  → NMI / nt!HvlSkCrashdumpCallbackRoutine
  → nt!KeBugCheckEx (0x20001)
```

`intelppm.sys` is Microsoft's Processor Device Driver, version `10.0.26100.9818`; the kernel image is `10.0.26100.9974`. Individually serviced Windows component versions differing does not itself establish a bad installation. The dump also reports `Hypervisor.RootFlags.IsHyperV=1` and VSM availability.

**Not established:** the defect responsible for failing that idle transition. Firmware/CPU stability, OS hypervisor behavior and processor-power-management compatibility remain candidates. The `intelppm` bucket identifies the observed path; it is not proof that the driver binary is defective or the CPU is damaged. Two browser tabs were open, but timing alone is not a causal test. There is no Ascend/PostgreSQL/Strata/browser frame in the captured crashing stack, and OLE's containers did not restart. This does not exclude an application exposing a lower-level problem under some workload.

The desktop reboot also stopped its local model and SSH forwards: no listeners were found on the inspected app-forward/model ports at investigation time. OLE's apps remained up, but desktop preview/model access can be interrupted by that lost bridge. Investigation did not restart those services or change host configuration to hide the current state.

## Administrator copy and symbol validation completed

Normal file access to the Windows dump was initially denied. After the operator explicitly requested elevation and offered to approve it, an administrator PowerShell process performed only this copy into the private diagnostic workspace, then exited:

```powershell
Copy-Item -LiteralPath 'C:\Windows\Minidump\111426-14875-01.dmp' -Destination 'E:\Gigs\Couch\Ascend\output\rca\2026-11-14\111426-14875-01.dmp'
```

No ACL change/take-ownership was attempted. Microsoft WinDbg's portable x64 CDB/engine/extensions were obtained from the [official download](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/), extracted locally, and their Microsoft Authenticode signatures verified. No system-wide debugger installation was performed. Raw dumps, debugger binaries/symbols and detailed forensic logs are Git-ignored under `output/rca/`.

Initial automatic symbol-server image fetching stalled. An intermediate run lacked complete kernel symbols and reported `WRONG_SYMBOLS`; that result was rejected, not treated as a diagnosis. Matching signed local kernel/Intel driver images and their exact GUID/age PDBs were then used. Public PDBs were downloaded directly from Microsoft's symbol server; no dump was uploaded. Final analysis is `output/rca/2026-11-14/debugger-final.txt`, and the prepared `analyze-dump.ps1` now replays from the validated local cache. No forced symbol-mismatch loading was used.

## Next investigation and mitigation boundary

The next target is CPU-idle/Hyper-V compatibility and firmware/CPU settings, rather than rewriting the app or adding RAM on OLE. First review whether the BIOS uses Intel Default Settings and whether any manual overclock/undervolt/power tuning is active; Windows observations do not expose all those settings. Check the exact board/OS advisories before selecting an update. The observed BIOS/microcode is recent, so an old generic microcode recommendation is not evidence that a fix is missing.

[Intel's official 0x12F notice](https://community.intel.com/t/intel-core-13th-and-14th-gen-vmin-shift-instabilty-update-new-microcode-update-0x12f/132113/1) documents a historical low-activity/multi-day stability issue for this CPU family and recommends Intel defaults/current BIOS. It is relevant context, not proof that this crash has the same defect or that the currently observed 0x137 is missing that mitigation. This incident does not justify a CPU-degradation/RMA conclusion by itself.

A Windows module reported by `!analyze` is a lead, not automatic proof that its driver file is the root defect. Any subsequent mitigation should be one controlled change with rollback and an observation period; no corrective change or repeatability test has yet validated a fix.

Do not disable VBS/Hyper-V, alter BIOS/C-states/voltages, flash firmware, uninstall updates or run crash-provoking stress tests solely from this stop code. No such changes were made during this investigation. Exact hardware/driver causation remains open rather than fabricated.
