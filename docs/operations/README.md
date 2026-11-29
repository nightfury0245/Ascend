# Operations records

**Read first:** [canonical infrastructure map](INFRASTRUCTURE.md) — Alpha hosts the site; OLE owns the assigned backend/data/small AI; desktop runs Strata. Current routing, intended routing, credentials/access locations, recovery and cutover gaps are distinguished explicitly.

**Live:** [new /play deployment](PUBLIC_SIDE_BY_SIDE.md) uses the existing tunnel/hostname and a separate OLE public DB/backend; old root site is preserved. Use this current release over earlier pending-cutover statements below.

Network/access: [Alpha direct cable and SSH/sudo](LINUX_LAN_TESTER_HOST.md). Wired DNS/HTTPS and connection reactivation validated; temporary setup service closed. Subsequent `/play/` hosting is live as linked above; no old Alpha/OLE account/data migration was performed.

Latest voice route: [foreground internet calls/schema0011](../implementation/INTERNET_CALLING_2026-11-15.md). OLE speech, Strata text reasoning; PSTN worker retired, no provider onboarding required.

Current: [Ascend A active / B archive and calling gate](ASCEND_A_CONSOLIDATION.md). Historical comparison procedures are superseded; B must not restart by default.

Operations documentation describes known environments and safe procedures. It never authorizes a deployment by itself.

| Environment/subject | Record | Current boundary |
|---|---|---|
| OLE backend/data/small-AI host | [OLE_OPERATIONS.md](../OLE_OPERATIONS.md) | new public project plus preserved private main/A; private mTLS API18443 |
| Alpha public site/edge host | [PRODUCTION_OPERATIONS.md](../PRODUCTION_OPERATIONS.md) | `/play/`→OLE; original root/backend/DB deliberately retained |
| Docker deployment | [DEPLOYMENT.md](../DEPLOYMENT.md) | reference deployment instructions |
| Desktop Strata/SSH standby | [Desktop mitigation and standby](DESKTOP_STANDBY_AND_HYPERVISOR.md) | restart deferred by operator; postboot checks pending |
| Android development phones | [Install and reconnect](../../mobile/android/README.md) | installed on Redmi/Pixel; OLE via desktop ADB/SSH; not standalone mobile access |

Before any operational action, create or update a dated log entry with the owner, intent, environment, verification evidence and rollback plan. Never place secrets or personal data in these records.
