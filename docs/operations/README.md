# Operations records

Operations documentation describes known environments and safe procedures. It never authorizes a deployment by itself.

| Environment/subject | Record | Current boundary |
|---|---|---|
| OLE private Docker/test host | [OLE_OPERATIONS.md](../OLE_OPERATIONS.md) | private LAN/loopback; no broad Strata exposure |
| Alpha production host | [PRODUCTION_OPERATIONS.md](../PRODUCTION_OPERATIONS.md) | frozen; no change in this documentation pass |
| Docker deployment | [DEPLOYMENT.md](../DEPLOYMENT.md) | reference deployment instructions |

Before any operational action, create or update a dated log entry with the owner, intent, environment, verification evidence and rollback plan. Never place secrets or personal data in these records.
