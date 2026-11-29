# Active Ascend A (legacy folder name)

Only A starts by default. B has archived profile/restart disabled; do not enable it without a new operator request and port/data review. `prepare.ps1` refuses retired A/B initialization. `start.ps1` starts A without building/seeding/resetting/importing.

Build/check from OLE's main checkout, then pin tested images as `ascend-a-{backend,web}:20261115`. Backend schema0011 adds foreground internet calling; frontend retains direct-start/resume/cache fixes. Personal deployment follows that feature line with a separate existing DB.

[Consolidation runbook](../../docs/operations/ASCEND_A_CONSOLIDATION.md) covers private archive, redirect and recovery. Keep generated bootstrap/env private. Never replace A with B data casually. Physical production Alpha remains frozen.
