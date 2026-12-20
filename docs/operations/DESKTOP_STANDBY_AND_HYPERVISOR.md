# Desktop hypervisor removal and Ascend standby

**Current host map,2026-11-16:** [Alpha/site → OLE/backend/small AI → desktop/Strata](INFRASTRUCTURE.md). Alpha network/sudo access is now validated; B is archived, not a running second comparison app. The role table and provider statements below describe this incident's historical14Nov snapshot. Desktop reboot remains deferred; no runtime change is made by the current documentation update.

**ID:** `OPS-DESKTOP-001` · **Date:** 2026-11-14, Asia/Kolkata  
**Authority:** after the crash analysis, the operator explicitly requested removal of the unneeded desktop hypervisor and continued app/AI standby. **State:** configuration applied; desktop restart and postboot verification pending. This is a mitigation, not proof that all future crashes are prevented.

**Operator restart decision (2026-11-14):** operator will restart the desktop later. Do not initiate a restart now or repeat the timing request. Resume effective-disable and recovery checks after the operator's restart and sign-in; current model/app readiness does not validate postboot recovery.

## Host responsibilities

| Host | Runs here | Virtualization |
| --- | --- | --- |
| Desktop `ALKETRON_PC` | Native Strata IQ3_S, source tools, private SSH supervisor | Hyper-V/VMP disabled; boot launch Off; takes full effect after reboot |
| OLE | Main app, both comparison apps, PostgreSQL, backup and calling worker | Docker/WSL virtualization retained; do not apply desktop-removal script here |
| Alpha | Existing production | Frozen/untouched |

The desktop's stopped `BitHeroBot-VM` and stopped `docker-desktop` WSL2 distribution were found before removal. No VM, virtual disk, WSL distribution or Docker data was deleted. Those desktop VM workloads cannot run while the required hypervisor is disabled. Feature payloads were retained for supported rollback instead of manually deleting Windows files.

## Applied desktop mitigation

- Disabled Windows optional features `Microsoft-Hyper-V-All` and `VirtualMachinePlatform`; verification also reports `Microsoft-Hyper-V-Hypervisor` Disabled. Hypervisor Platform and Windows Sandbox were already disabled.
- Set current Windows boot entry `hypervisorlaunchtype Off`.
- Set DeviceGuard `EnableVirtualizationBasedSecurity=0` and HVCI `Enabled=0`. These disable virtualization-based kernel protections, including Memory Integrity. This security tradeoff was explained before applying the operator's request. No Credential Guard/UEFI-lock bypass or Secure Boot changes were made.
- Removed the desktop Docker Desktop autorun entry; Docker data and installed programs remain. Docker hosting belongs on OLE.
- Checked the C: volume with native `manage-bde -status`: Fully Decrypted, Protection Off, no key protectors. No encryption/protector state was changed or suspended.
- Did not alter BIOS voltages/C-states/microcode, Defender, Firewall or automatic-crash-restart policy. No reboot was initiated by the removal script.

`HypervisorPresent` remains true until the required restart. Disabled feature/configuration states are not postboot evidence that the live hypervisor has stopped. After reboot verify the runtime condition below before declaring mitigation active. Long-term stability still needs observation; the [RCA](incidents/2026-11-14_DESKTOP_HYPERVISOR_CRASH.md) identified the CPU-idle/Hyper-V failure path, not a proven defective component.

## Standby and automatic recovery

`Ascend Desktop Standby` is a Windows scheduled task for the signed-in operator with **Limited** run level. It starts 30 seconds after logon and runs `deploy\desktop\standby.ps1` hidden. It was also started and verified during setup. It is not a stored-password/system service: desktop model availability requires the user to sign in after restart.

The supervisor:

1. Uses a single-instance mutex and checks Strata's `/health`; it does not start duplicate model servers or kill an unrelated process occupying port 8080.
2. Starts the existing `J:\model\Strata\.venv\Scripts\python.exe` and saved IQ3_S config, without opening a browser. No new GPU models were installed.
3. Starts the model server empty, with no free-RAM check (see "Strata on demand"), and backs off for five minutes between launches. An alive/busy server is not killed because one health request failed; a hung process can still need manual diagnosis. Strata owns its internal engine reload behavior.
4. Opens/reconnects key-only SSH with pinned host verification and loopback-only forwards:
   - desktop 18080 → OLE main web 8080;
   - desktop 18082/18083 → OLE comparison 8082/8083;
   - OLE 18090 → desktop Strata 8080.
5. Writes readiness/liveness/free-RAM/hypervisor status to `output\runtime\desktop\status.json`, with local logs and no provider secrets or raw user prompts intentionally added to the status record. These transient outputs are Git-ignored.

On OLE, `Ascend OLE Docker Startup` runs `deploy\ole-docker-startup.ps1` in Oleve's interactive logon session. It starts Docker Desktop only if the engine is unavailable, checks readiness for up to five minutes and records the result. Manual setup check passed with Docker ready and LastTaskResult 0. This supplements OLE's previously false Docker autostart setting without rewriting its credential configuration. **OLE still requires a signed-in user**; no Windows auto-login/password storage was configured. Existing container restart policies resume the deployed services when the engine starts.

OLE's AC sleep timeout was already zero and left unchanged; battery sleep behavior was preserved. No public model/database ports or router/firewall changes were introduced.

## Validation before reboot

- Main and both comparison `/api/v1/ready` endpoints passed through the restored desktop forwards.
- Desktop Strata `/health` reported the configured `qwen3.8-flash-next-iq3_s` model loaded. The supervisor task was Running at Limited privilege.
- Real synthetic requests **from inside OLE's backend** returned valid readiness JSON: fast/no-thinking **3.151 s**, reasoning enabled with budget 256 **6.137 s**. Exact synthetic inputs/outputs are in OLE `deploy\runtime-evidence\strata-readiness.json` and `strata-deep-readiness.json`. No player changes or provider requests.
- Windows PowerShell 5 checks covered the mutex, saved JSON array shape, present/absent configuration values and native child exit-code handling. Initial preflights stopped before hypervisor mutations on a slow BitLocker module query and compatibility/optional-value handling; those operational-script issues were corrected. Native BitLocker output then confirmed the unencrypted baseline.
- Elevated execution only performed the backed-up desktop changes. Supervisor/model/tunnel run as the normal user. No persistent elevated command broker was installed.

No full app test rerun was needed for operational scripts/configuration; earlier application tests remain historical evidence, not a new validation claim. Reboot recovery has not yet been observed.

## Reboot and postboot checks

Obtain the operator's restart timing after their work is saved. Keep OLE running. At the next desktop sign-in allow the supervisor/model to warm, then run:

```powershell
Get-CimInstance Win32_ComputerSystem | Select-Object HypervisorPresent
Get-CimInstance -Namespace root/Microsoft/Windows/DeviceGuard -ClassName Win32_DeviceGuard |
  Select-Object VirtualizationBasedSecurityStatus,SecurityServicesRunning
Get-CimInstance Win32_OptionalFeature |
  Where-Object Name -in 'Microsoft-Hyper-V-All','Microsoft-Hyper-V-Hypervisor','VirtualMachinePlatform' |
  Select-Object Name,InstallState
& 'E:\Gigs\Couch\Ascend\deploy\desktop\standby.ps1' -CheckOnly
Invoke-RestMethod http://127.0.0.1:18080/api/v1/ready
Invoke-RestMethod http://127.0.0.1:18082/api/v1/ready
Invoke-RestMethod http://127.0.0.1:18083/api/v1/ready
```

Expected: HypervisorPresent false, VBS not running, named features disabled, model loaded and all three app checks ready. If protections/hypervisor are still active, inspect the recorded boot/policy state; do not bypass firmware locks or disable Secure Boot. If the same crash recurs, preserve the new dump; do not continue calling this a validated fix.

## Backups and rollback

Private evidence lives at `output\rca\2026-11-14\hyperv-removal`: original feature states, current-entry BCD text plus full export, the two original security configuration values, Docker autorun, stopped-VM inventory and final `result.json` (`configured_reboot_required`). Do not overwrite this baseline on a repeated removal run. Resume mode is limited to reviewed preflight states; it is not an arbitrary script runner.

If rollback is needed, first review any intervening boot/encryption changes. From an administrator PowerShell run `E:\Gigs\Couch\Ascend\deploy\desktop\restore-hypervisor.ps1`. It restores only this mitigation's prior feature/configuration/boot-launch/autorun settings, does not import the whole BCD store, does not touch VM disks and does not reboot automatically. Restart is required. The separate normal-user Ascend standby task remains useful and is not removed by virtualization rollback.

## Calling readiness boundary

OLE's calling worker is up, operator destination remains privately configured, and owned preview/outbox/consent gates remain available. The actual account's calling consent is off; no provider is connected, live dialing is disabled, recording/scheduled calls are off. This setup does not enable them automatically.

Remaining external dependency: a usable calling-provider account/caller ID and destination verification. The implemented first adapter is Twilio. A real manual carrier test must follow provider setup and the account's explicit calling opt-in. Continuous conversation, STT/DTMF and automatic coaching calls are still future stages. **No actual phone call was placed during standby recovery.**

References: [Microsoft feature/boot disable procedure](https://learn.microsoft.com/en-us/troubleshoot/windows-server/virtualization/block-users-from-running-virtualization-features-on-specific-computers), [dependent security features](https://learn.microsoft.com/en-us/troubleshoot/windows-client/application-management/virtualization-apps-not-work-with-hyper-v), [calling pilot](../implementation/CALLING_PILOT_2026-11-14.md).

## Pausing Strata (2026-12-09)

While `output/runtime/desktop/pause-model` exists, `standby.ps1` does not start Strata but keeps the SSH forwarding up. The file does not stop a running model; end its `server.py` process tree too. Delete the file to resume (since 2026-12-15 the server starts empty; see "Strata on demand").

## Wi-Fi guest access to Strata (2026-12-14)

Operator asked for Strata to be usable from a friend's laptop on the home Wi-Fi.

- **Before:** `strata-iq3_s.json` had `"host": "0.0.0.0"` and no API key, and the system Python's Private-profile firewall rule let any Wi-Fi device use Strata, its settings and its tools. It now says `127.0.0.1` (backup `J:/model/Strata/strata-iq3_s.20261214-193056.pre-lan-gate.json`); Ascend is unaffected because its SSH bridge lands on loopback.
- **Gate:** `deploy/desktop/strata_gate.py`, started and restarted by `standby.ps1`, listens on `0.0.0.0:8091` with the system Python (the existing Private-profile rule; no firewall change; Public-profile cable is not covered). Keys: one per line in git-ignored `output/runtime/desktop/friend-keys.txt`, re-read on every request (delete a line to revoke; delete the file and the gate stops at the next restart).
- **Rules:** the chat page, its files and `/health` are open; everything else needs a key. Settings, config, workspace, MCP, load/unload/VRAM, slots and monitor routes return 403 even with a key. `strata_mcp` is removed from request bodies, so guests never run Strata's tools on this PC. `/metrics` is returned without the request list.
- **Checks:** `deploy/desktop/test_strata_gate.py` passes. From OLE (192.168.1.7), against a GPU-free mock Strata: page and health 200, chat without key 401, OpenAI and Anthropic calls with key 200, `/unload` 403, port 8080 no longer reachable. The chat page streamed a reply through the gate in a browser. Not yet tried with the real model or from the friend's laptop.
- **Friend handout:** git-ignored `output/runtime/desktop/strata-for-friend.html` (contains the key).

## Strata on demand (2026-12-15)

Operator asked for the model to load only when someone asks. `standby.ps1` now starts Strata with `--lazy --idle-unload 900 --min-free-vram-mib 9000` and no longer waits for 48 GiB of free RAM (the server starts empty).

- Measured: server up in 5 s with 0 MiB VRAM. A cold request from OLE through the friend gate answered in 76 s; after `POST /unload` (VRAM 0 MiB, 42.6 GiB RAM free) a reload answered in 65 s.
- Ascend: the Quest Builder's wake call (90 s) and build limit (150 s) cover a load. Calls under the general 30 s limit, the 60 s follow-ups and the 10 s practice generation fall back to their non-AI path on a cold load.
- A load while another program holds more than ~3 GB of VRAM gets 503. The `pause-model` file still keeps the server off entirely.
- The idle unload fired on its own on 2026-12-15 at 16:58 (`model unloaded after 900 s idle`).
- Not yet observed: a load refused during a real game.
