# Direct-cable Linux tester host

Whole-system roles, ports, startup and pending site/backend split: [canonical infrastructure map](INFRASTRUCTURE.md). This file owns the detailed cable/SSH history and rollback, not a separate architecture.

**ID:** `OPS-LAN-001` · **Date:**2026-11-16, Asia/Kolkata. **Current: cable internet, dedicated SSH/sudo and automatic DNS recovery validated.** Existing Alpha applications/databases were not redeployed. Desktop reboot/real upstream outage and hostile-device testing remain unperformed; binding is practical IP/MAC association, not spoof-proof authentication.

## Validated result — supersedes pending records below

Operator installed the requested SSH bootstrap. Strict existing host-key verification passed; login as `ascendops` and `sudo -n id -u` returned0. Initial Wi-Fi SSH enabled inspection; Alpha's existing UFW allowed22 only from192.168.1.0/24, so added **only** TCP22 on eno1, source192.168.137.1, destination192.168.137.2, comment `Ascend desktop SSH`. Dedicated key SSH/sudo now work over the cable. Password login for the new ops account is locked; existing admim/sshd settings remain intact.

Actual remote MAC read-back confirmed the script bug: normal `nmcli -g` returned `B4\:B6\:86\:91\:E4\:38`, while `--escape no` returned the correct unescaped address. Corrected setup ran directly over Wi-Fi SSH to avoid losing administration while activating the cable. Pre-correction root-only snapshots are under `/var/backups/ascend-network/` (profile/resolved status only, no secrets).

Validated result report at `2026-11-15T22:41:32Z`: configured=true, **wired_https_exit0, wired_dns_exit0**, source192.168.137.2. Independent cable SSH read-back found eno1 DNS1.1.1.1/9.9.9.9, routing domain `~.`, DNS default-route enabled, and route to1.1.1.1 via192.168.137.1/eno1. No-cache DNS query returned network data on eno1; HTTPS bound to eno1 passed. Desktop NAT sessions independently confirmed .137.2→1.1.1.1:53 and public443.

Then deactivated/reactivated only the dedicated Alpha connection through the retained Wi-Fi SSH session. **Automatic dispatcher DNS recovery, fresh DNS and wired HTTPS all passed again**, without manually invoking the DNS hook. Subsequent cable SSH/sudo still worked. Hook owner/mode root:root0700, sudoers root:root0440, profile autoconnect=yes and DNS host routes persisted. Wi-Fi profile, generic default preference and IPv6 configuration remain unchanged; generic unbound traffic may still use Wi-Fi. No physical unplug, machine reboot or actual upstream Wi-Fi outage was tested.

Desktop read-back: sole IPv4 default route Wi-Fi2, Ethernet DHCP off/received-default-route ignored/router discovery off, IPv4 forwarding enabled only as configured, IPv6 forwarding off, NAT192.168.137.0/30 Active, permanent peer mapping and **zero incoming NAT port mappings**. Existing OLE forwards18080/18082 remain ready. Alpha Docker web/backend/DB/filebrowser report healthy; its Ascend readiness is on loopback8083 (HTTP200 JSON), while8080 is File Browser. No Alpha deployment/migration/service restart was performed.

Temporary setup listener and its specific Windows firewall exception were closed and their absence verified at `2026-11-15T22:43:40Z`; `/a` and `/s` downloads are no longer live. Dedicated SSH, NAT, guards and Alpha DNS hook remain. No more local command entry is needed for routine authorized administration.

### Direct access

From this desktop (private key must stay here):

```powershell
ssh -i C:/Users/ALKETRON/.ssh/ascend_alpha_ed25519 -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o HostKeyAlias=192.168.1.2 ascendops@192.168.137.2
```

For noninteractive checks add `-o BatchMode=yes`; use `sudo -n` for approved administrative commands. The key disables PTY/forwarding via `restrict`, so prefer noninteractive commands. Alternate verified Wi-Fi host is192.168.1.2 if cable administration needs recovery. Neither ops sudo access nor this network release authorizes erasing or blindly replacing Alpha's app/DB; complete the hosting audit/backups below first.

## Historical SSH access preparation — subsequently installed

Operator reported the correction stopped at **Existing profile MAC differs** and explicitly requested sudo SSH access so the agent can complete work directly. The comparison used nmcli's escaped terse output; changed the caller to `nmcli --escape no -g ...` before comparing the MAC. Escaped colon formatting is the suspected cause; actual remote profile read-back is still needed. The script correctly stopped before changing DNS/routes on that failed rerun.

Prepared a dedicated ED25519 desktop key at `C:\Users\ALKETRON\.ssh\ascend_alpha_ed25519` with inherited ACLs removed and only the current Windows user granted file access. Private key is outside the repo and never served/copied. Public fingerprint: `SHA256:57QsbCfzQWACV6tRnk76vHv4EZJhJ69E06ckCYtFRnU`. It has no passphrase for unattended operations; source-address restrictions and Windows file ACLs are compensating controls, not protection against desktop-account compromise.

Temporary local helper now serves `/s`: rendered `deploy/desktop/alpha-ssh-bootstrap.sh.in` containing only the public key. Operator's one-time local command:

```bash
curl -f 192.168.1.171:8787/s -o /tmp/s && sudo bash /tmp/s
```

The reviewed bootstrap verifies root, hostname and physical MAC; creates **ascendops**, locks password login, installs the key with `restrict,from="192.168.1.171,192.168.137.1"`, and adds only `/etc/sudoers.d/90-ascendops` granting that dedicated account noninteractive full sudo, as requested. It syntax-checks sudoers and verifies root execution via `runuser`/`sudo -n`; refuses a differently configured existing account/sudoers entry. Existing admim login/authorized keys/sshd configuration are not replaced. This is administrative access: possession of the desktop key from an allowed source grants root through sudo. No public SSH port/router exposure is created.

**Installation/SSH connection pending.** After bootstrap, use the dedicated key with strict existing Alpha host-key verification (`HostKeyAlias=192.168.1.2`) when connecting to `ascendops@192.168.137.2`. Then inspect actual escaped/unescaped MAC, run the reviewed network correction with sudo and verify cable DNS/HTTPS; do not infer completion from script preparation. Existing application/database deployment remains untouched and needs its separate audit/backup path.

Revoke this grant by removing only the dedicated account's public-key entry and `/etc/sudoers.d/90-ascendops`, checking active ops sessions, then removing the unused locked account if desired. Do not delete admim keys or unrelated sudoers entries. DHCP changes to this desktop's Wi-Fi address can prevent that allowed-source login; the stable cable source192.168.137.1 remains intended.

## Earlier verification — active cable, DNS correction then pending

Newest requested Pixel photo and `alpha-linux-result.json` show the one-line setup succeeded: NetworkManager profile UUID `d8c41908-012f-4760-bfde-e19b048099ef`, eno1=192.168.137.2/30, configured=true, wired HTTPS exit0. The report arrived from the cable address192.168.137.2 at `2026-11-15T22:26:57Z`; desktop WinNAT sessions show that source reaching public TCP443, and cable ping succeeds. Initial failed DNS metadata was preserved separately before retry.

The same photo shows `resolvectl` failure: **No appropriate name servers or networks for name found**, exit1. Also, Alpha's general `ip route get 1.1.1.1` still selected wlo1 at that moment. Thus HTTPS transport through eno1 passed, but its hostname lookup could have relied on Wi-Fi; do not claim independent wired DNS or that generic unbound browser traffic prefers cable. Wi-Fi profile/settings were retained.

Updated setup script now adds only two explicit DNS-server /32 routes to the dedicated wired profile and registers eno1 DNS in systemd-resolved. A root-owned mode0700 dispatcher hook `/etc/NetworkManager/dispatcher.d/70-ascend-cable-dns`, scoped to this profile/interface/MAC on `up`, reapplies the DNS servers, routing domain `~.` and default-DNS-route flag after activation. It refuses a differing pre-existing hook. No global NetworkManager/systemd-resolved restart or config replacement. This intentionally prefers cable DNS while that link is active without modifying Wi-Fi profiles. Operator was asked to rerun the **same short download command**; second-run DNS/HTTPS results are pending. The corrected script and syntax were checked locally, not yet validated on Alpha.

The temporary helper was restarted through an identity-checked stop of only its own listener; its old firewall rule was removed before recreation. GET now reads the current setup script, result reports retain timestamped copies, and request reads have a timeout. Local GET verified the updated DNS script. Cleanup after stopping the sharing must also remove only the new DNS hook and revert eno1's resolved state; deleting/deactivating the dedicated profile removes its added routes. No outage/reboot/reconnect or hostile-device test has passed.

## Earlier state — Alpha identified, desktop gateway configured

Operator-authorized retrieval of the latest Pixel camera photo showed `admim@alpha`, Ethernet `eno1` Up with MAC `B4:B6:86:91:E4:38` and no IP address. Wi-Fi `wlo1` remained192.168.1.2/24; Docker bridges already existed. The photo is private ignored runtime evidence, not published documentation. SSH to192.168.1.2 passed existing strict known-host verification but rejected default/available worker-key authentication. No password, new key or remote shell access was obtained.

`deploy/desktop/share-alpha-cable.ps1` now configures a single explicit WinNAT named `Ascend-Alpha-Cable`, internal prefix192.168.137.0/30. Desktop Ethernet is192.168.137.1/30 with no gateway, DHCP off, default routes ignored and router discovery off. IPv4 forwarding is enabled on this dedicated interface; IPv6 forwarding stays disabled. Wi-Fi remains the sole IPv4 default route. There is no bridge, ICS, DHCP server or incoming NAT port mapping.

Alpha's only intended usable remote address is192.168.137.2/30. A persistent neighbor entry binds that address to its photographed Ethernet MAC. Active entry verified `Permanent`; persistent `netsh` output verified the same IP/MAC. This limits ordinary replacement devices, but is **not cryptographic authentication or a spoof-proof MAC firewall**: a device spoofing both allowed IP and MAC can impersonate Alpha. Strong hostile-device enforcement would need authenticated transport or a capable managed gateway. Do not describe the cable as physically one-directional; replies are required. The enforced direction is the desktop's upstream route, not one-way packet transmission.

Read-back confirmed NAT Active, prefix/forwarding/address/route settings persistent, no cable default route, and Wi-Fi HTTPS TCP success. Both existing OLE app forwards (`18080`, `18082`) still return ready. No reboot, real Wi-Fi outage, cable-reconnect, unauthorized-device or Linux end-to-end traffic test has passed yet.

### Pending local Alpha step

**Typing shortcut, 2026-11-16:** the newer Pixel photo showed the long command failed before profile creation (`ethernnet`; the entered setting also had a spelling error). No successful Alpha activation is recorded. To avoid more manual typing, a temporary desktop helper serves **only** `deploy/desktop/alpha-cable-setup.sh` at `/a`, not the repository. Operator command:

```bash
curl -f 192.168.1.171:8787/a -o /tmp/a && sudo bash /tmp/a
```

`deploy/desktop/start-alpha-setup.ps1` opens one named TCP8787 firewall exception scoped to Alpha's Wi-Fi/cable source addresses and the two desktop interfaces/addresses, then runs `serve-alpha-setup.py` for at most30minutes and removes that rule on normal completion. HTTP handler independently permits only those source addresses (plus loopback for GET checks); no directory listing, arbitrary path, execution endpoint or credentials are served. Results accept only the cable source192.168.137.2 and three bounded status fields; runtime report remains private. Plain local HTTP is not authenticated against a hostile LAN attacker. This temporary delivery helper is not a public hosting endpoint; hard process termination may leave its named rule for explicit cleanup.

The Linux script verifies hostname/root/physical MAC, refuses duplicate or differently bound existing profiles, creates/reuses only the dedicated connection, and leaves Wi-Fi/Docker/apps untouched. It runs an IPv4 HTTPS request bound to eno1 and a no-cache DNS query on eno1, then POSTs exit-code metadata back over the cable. No SSH key, passwordless sudo or deployment access is added. Desktop delivery and path/source rejection checks passed; Linux execution/results are still pending. The long commands below remain the canonical equivalent configuration.

Requested operator to run the following on Alpha; completion is not yet confirmed. It creates a separate NetworkManager profile for the wired interface without changing its Wi-Fi profile or Docker bridges:

```bash
sudo nmcli con add type ethernet ifname eno1 con-name ascend-desktop-cable 802-3-ethernet.mac-address B4:B6:86:91:E4:38 ipv4.method manual ipv4.addresses 192.168.137.2/30 ipv4.gateway 192.168.137.1 ipv4.dns "1.1.1.1 9.9.9.9" ipv4.route-metric 20 ipv6.method disabled connection.autoconnect yes
sudo nmcli con up ascend-desktop-cable
```

If a profile with that name already exists, inspect its UUID/configuration rather than adding duplicates. After activation, verify `ip -4 route get 1.1.1.1`, `ping -c 2 192.168.137.1` and `curl -4 --interface eno1 -I --max-time 15 https://www.microsoft.com`. A normal browser test alone can silently use Alpha's still-active Wi-Fi. A DNS lookup also needs verification over the intended wired path. Remote administration still requires an authorized Alpha login/key; do not infer access from the photograph.

### Implementation observations and rollback

Windows rejected `New-NetNeighbor -PolicyStore PersistentStore`; supported `netsh interface ipv4 add neighbors ... store=persistent` was used. This Windows client also rejected simultaneous explicit external/internal NAT prefixes; final NAT uses the internal prefix and existing sole Wi-Fi default route. It is not explicitly pinned to the Wi-Fi adapter: adding another upstream adapter/default route needs review. Failed setup attempts removed their own new NAT and restored changed forwarding; snapshots/results were retained privately. A no-static-mappings lookup initially raised object-not-found and was corrected to enumerate/filter, after which final configuration succeeded.

To stop this sharing without touching OLE/other networks: remove only `Ascend-Alpha-Cable`, disable Ethernet3 IPv4 forwarding, and remove only192.168.137.2's active/persistent neighbor entry. Keep the route/DHCP guard unless explicitly restoring the original cable behavior. On Alpha, deactivate the newly created `ascend-desktop-cable` profile and remove only that profile if requested. Original Wi-Fi/bridges remain intact. Full pre-guard rollback uses the earliest snapshot below. User-deferred desktop reboot is still pending; postboot verification is required before an uptime claim.

## Earlier cable-connected verification — before Alpha photo

Ethernet3 reports Up at 1Gbps. Elevated guard rerun completed at `2026-11-15T21:58:54Z` (03:28:54 IST): static192.168.137.1/24, DHCP disabled for IPv4/IPv6, received default routes ignored, router discovery disabled, metric5000, no cable gateway and forwarding disabled. Active/persistent route guards and DHCP-reply firewall rule passed their assertions. IPv4's only default route remains Wi-Fi2; an HTTPS TCP probe succeeded over Wi-Fi2. No reboot/failover-disconnection test was performed.

Windows retains the previous trusted router DNS192.168.1.1 on Ethernet despite clearing its static DNS field. DHCP is disabled and DHCP replies blocked, so this is a cached pre-existing value, not a newly accepted cable resolver. Guard now checks that any retained IPv4 DNS value belongs to the current Wi-Fi resolver list; it does **not** claim Ethernet DNS is empty. No global DNS/network reset was applied.

Elevated sharing inventory confirmed ICS disabled on all three adapters and no explicit WinNAT objects. No bridge or sharing was enabled. Two bounded physical-interface-only header captures found no peer packets; the second captured this PC's ARP request for192.168.137.2, confirming the capture path works, but no reply. Capture filters were empty. The physical link alone does not identify the laptop or prove that Linux networking is configured.

**Input requested at that stage:** `hostname; ip -br link; ip -br addr`. Subsequently fulfilled by the operator's Pixel photo, as recorded above. Linux internet access, actual outage protection testing and tester hosting remain unverified. Runtime evidence is private under `output/runtime/network-sharing`; no Wi-Fi capture or packet-monitor driver installation was used.

## Observed desktop baseline

Read-only audit: Wi-Fi2 is upstream, IPv4 default192.168.1.1 and desktop192.168.1.171, interface metric40. Physical Ethernet3 (IntelI226-V, desktop NIC MACFC-9D-05-93-04-14) is disconnected, DHCP enabled, metric5, default routes accepted and IPv6 router discovery enabled. Thus a cable-side router could become a preferred upstream. This is a plausible failure mechanism, not proof of the earlier booster incident's cause. The MAC above is **the desktop NIC**, not the Linux laptop's MAC.

SharedAccess service runs, but reading its sharing configuration requires administrator access and returned access denied. Do not infer sharing is enabled from the service. A Hyper-V Default Switch remains present; do not re-enable/change Hyper-V/WSL/Docker or trigger the deferred desktop reboot for this task.

## Guard before cable / sharing

`deploy/desktop/guard-downstream.ps1 -Action Audit` passed read-only. Elevated `-Action Guard` verifies the physical adapter MAC/model and Wi-Fi, snapshots state under ignored `output/runtime/network-sharing`, then changes **only Ethernet3**: ignores received default routes, disables router discovery, sets explicit metric5000 and blocks inbound DHCP-client replies (UDP67→68) on that adapter. IPv6 DHCP is disabled. Wi-Fi/virtual adapters unchanged; no sharing/bridge/public listener/deployment enabled.

**Historical verification before cable:** `guard-result.json` then reported `status:guarded`, `dhcp_reply_filter:true`, `static_profile_pending_cable:true`. IPv4/IPv6 default-route rejection and router-discovery controls verified in ActiveStore and PersistentStore. Named firewall rule `Ascend-Downstream-Block-DHCP4-Client` is enabled, inbound block, correct interface/ports, with Windows firewall profiles enabled. TCP internet and DNS still worked through Wi-Fi; only Wi-Fi supplied the IPv4 default route. The connected verification above supersedes the disconnected state.

Initial attempts correctly failed strict DHCP verification: this disconnected Intel NIC reports `IPEnabled:false` and keeps its inactive IPv4 DHCP state. CIM static assignment rejected the persistent DHCP store; native persistent address commands did not make disconnected runtime DHCP report disabled. Do not claim runtime DHCP is off. The verified inbound DHCP-reply filter supplies the pre-cable guard; complete/verify static192.168.137.1/24, no gateway/DNS and DHCP-off **after link-up**, then enable sharing. Previous snapshots and failed results were retained during diagnosis; no global network reset or Wi-Fi disruption was used.

Rollback, if requested: unplug the cable, review the earliest pre-change snapshot (later snapshots include partial guard state), restore that interface's prior DHCP/metric/discovery/default-route/DNS values, and remove only the named rule created here. Recheck Wi-Fi/virtual adapters. No broad firewall reset or network-adapter removal.

After the guard, connect a cable **directly desktop↔Linux**, with no router/switch/extender in between. Identify and record the peer's NIC MAC, hostname, IP, SSH host fingerprint and deployment identity before enabling NAT. Do not assume Dheeraj is OLE or Alpha.

Desired topology: existing router/internet → desktop Wi-Fi → controlled NAT → dedicated Ethernet → Linux. The desktop gets no gateway/DNS/default route from this cable. Linux gets the desktop as its wired gateway. A lost Wi-Fi upstream should make the shared internet unavailable, while the private wired link may remain usable; it must not make Linux an upstream router for this PC. Recheck IPv4/IPv6 and DNS after enabling sharing, cable reconnection and later reboot. Do not rely on metric preference alone.

Windows ICS does not itself supply a MAC allowlist. A single physical peer is not cryptographic identity; static IP/MAC associations are not proof against spoofing. Do not claim strong per-device enforcement without an implemented, tested access policy. Identify the actual peer before selecting that mechanism. Avoid blanket firewall disabling or changing unrelated Wi-Fi profiles. If the old booster problem was Wi-Fi auto-connection to an obsolete SSID, that is separate from Ethernet route selection and needs separate identification.

## Hosting checkpoints after internet works

1. Verify Linux identity. The historical Alpha record is hostnamealpha/useradmim/192.168.1.2, previously frozen and without a deployment key. This new request must be mapped to the actual connected host before treating it as authorization to alter Alpha. Do not deploy to an assumed machine.
2. Audit existing Ascend checkout, images/services, current database/schema, volumes, backups and proxy/domain. Back up and restore-check before any migration/replacement. Keep OLE main/demo data intact; do not revive B or copy the private preview's auto-login bootstrap to a public host.
3. Produce a separate public tester deployment of current A with normal authentication, HTTPS, bounded registration and resource limits. No public DB/Docker/Strata/audio worker ports. Native app currently hardcodes localhost/ADB; that package is not an independent public/mobile-data build. Browser tester access is a separate release.
4. Configure traceable feedback/structured interaction logs with account/session/build IDs, clear data notice and retention. No raw CV/health notes, audio, passwords or full model transcripts in analytics; clicks do not establish gaze. Link tester feedback to reproducible build/version and actual errors/latency/outcomes.
5. Check external access, sign-in, quest/reward flow, permitted AI path, backups, restart recovery and rollback before handing out the link. Current speech, background-calling and human-efficacy limits still apply.

PC sharing is a dependency: desktop sleep/reboot, Wi-Fi outage or unplugging the cable can take the Linux host offline. A server cabled directly to the main router would avoid the desktop dependency. Public hosting must account for dynamic addressing/NAT/ISP reachability; no incoming router port or public tunnel has been opened yet.

References: [Microsoft interface route controls](https://learn.microsoft.com/en-us/powershell/module/nettcpip/set-netipinterface), [ICS enabling behavior](https://learn.microsoft.com/en-us/windows/win32/api/netcon/nf-netcon-inetsharingconfiguration-enablesharing), [Alpha record](../PRODUCTION_OPERATIONS.md).
