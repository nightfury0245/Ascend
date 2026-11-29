"""OLE call outbox worker. Claims commit before dialing; ambiguous dispatches are never automatically redialed."""
import logging
import re
import time

import httpx
from sqlalchemy import select

from app.core.config import get_settings
from app.core.timeutil import utcnow
from app.db import models as m
from app.db.session import session_factory
from app.domain import voice as policy
from app.services import voice

SID = re.compile(r"CA[0-9a-fA-F]{32}")


def call_api(settings, sid=""):
    return f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Calls{('/' + sid) if sid else ''}.json"


def dispatch_one(factory, settings) -> bool:
    with factory() as db:
        row = db.scalars(select(m.VoiceCall).where(m.VoiceCall.mode == "live", m.VoiceCall.status == "prepared")
                         .order_by(m.VoiceCall.created_at).with_for_update(skip_locked=True).limit(1)).first()
        if row is None:
            return False
        player = db.get(m.Player, row.player_id)
        blocked = voice.reason(db, player, settings, exclude=row.id)
        if blocked or row.destination_hash != voice.target_hash(settings):
            voice.event(row, "canceled", blocked or "destination_changed")
            db.commit()
            return True
        voice.event(row, "submitting", "dispatch_claimed")
        row.submitted_at = utcnow()
        job_id, script = row.id, row.script
        db.commit()

    status, code, provider_sid = "unknown", "dispatch_outcome_unknown_no_retry", None
    try:
        result = httpx.post(call_api(settings), auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            data={"To": settings.voice_test_number, "From": settings.twilio_from_number,
                  "Twiml": policy.twiml(script), "Timeout": "20", "TimeLimit": "45", "Record": "false"}, timeout=10)
        if 400 <= result.status_code < 500:
            status, code = "failed", "provider_rejected"
        elif result.is_success:
            body = result.json()
            if SID.fullmatch(str(body.get("sid", ""))):
                provider_sid = body["sid"]
                status = policy.PROVIDER_STATES.get(body.get("status"), "queued")
                code = "provider_accepted"
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        pass  # The provider may have received it. Keep the claim and reconcile; do not dial again.
    with factory() as db:
        row = db.get(m.VoiceCall, job_id)
        if row:
            row.provider_sid = provider_sid
            voice.event(row, status, code)
            db.commit()
    return True


def poll_calls(factory, settings):
    if not voice.provider_ready(settings):
        return
    with factory() as db:
        ids = db.scalars(select(m.VoiceCall.id).where(m.VoiceCall.status.in_(("queued", "ringing", "in_progress")),
                                                    m.VoiceCall.provider_sid.is_not(None)).limit(10)).all()
    for job_id in ids:
        with factory() as db:
            row = db.get(m.VoiceCall, job_id)
            sid = row.provider_sid if row else None
        if not sid:
            continue
        try:
            result = httpx.get(call_api(settings, sid), auth=(settings.twilio_account_sid, settings.twilio_auth_token), timeout=8)
            result.raise_for_status()
            status = policy.PROVIDER_STATES.get(result.json().get("status"))
        except (httpx.HTTPError, ValueError, TypeError, AttributeError):
            continue
        if status:
            with factory() as db:
                row = db.get(m.VoiceCall, job_id)
                if row and row.status not in policy.TERMINAL and row.status != status:
                    voice.event(row, status, "provider_poll")
                    db.commit()


def main():
    settings, factory = get_settings(), session_factory()
    logging.getLogger("httpx").setLevel(logging.WARNING)
    while True:
        try:
            dispatch_one(factory, settings)
            poll_calls(factory, settings)
        except Exception as exc:
            logging.error("Voice worker deferred an iteration: %s", type(exc).__name__)
        time.sleep(5)


if __name__ == "__main__":
    main()
