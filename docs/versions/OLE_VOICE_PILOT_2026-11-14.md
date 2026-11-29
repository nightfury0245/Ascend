# OLE voice pilot release

**ID:** `REL-OLE-VOICE-001` · **Date:** 2026-11-14, Asia/Kolkata  
**State:** deployed to private OLE; live calling disabled; no Alpha release. Uncommitted source snapshot from `feat/core-lanes-v1`.

This release puts the current activation/scan/support source, web, persistent PostgreSQL and new calling outbox/worker on OLE. Desktop retains Strata and private SSH forwarding. It exposes an operator-owned connection-test preview and settings consent; it does not implement continuous conversation, mobile audio capture or scheduled calls.

Compatibility: additive migrations `0006` and `0007` from OLE's existing older `0005`. Existing player and quest counts remain one each. No old migration was reapplied; the historical activation award correction command was not run. New voice tables contain consent and masked call audit, never raw target numbers. Existing owner APIs remain; new `/api/v1/voice` routes require onboarded authentication.

Validation: restored backup upgraded separately before live rollout; 265 backend tests on OLE's isolated database, 30 frontend tests and production build passed. Existing-player Status and schema compatibility checked. Preview performed without provider activity or reward changes. Two synthetic Strata bridge probes and one local CPU TTS rehearsal are archived in [evidence](../../output/voice-pilot/2026-11-14/README.md).

Rollback: [backup and host runbook](../OLE_OPERATIONS.md#verified-ole-release--2026-11-14). The legacy `0005` archive is absent; automatic downgrade refuses it. Prefer a forward fix or reviewed restore with writers stopped and fresh data preserved. Prior-image rollback tags were unavailable. Never erase the persistent volume to roll back.

Remaining: provider account/caller ID/destination verification, one manual transport test, then interruption/DTMF and measured STT/TTS work. Human usefulness, sustainable engagement and learned-policy efficacy remain unproven. See [implementation](../implementation/CALLING_PILOT_2026-11-14.md) and [traceability](../traceability/VOICE_PILOT.md).
