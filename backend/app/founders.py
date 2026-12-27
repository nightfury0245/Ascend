"""The founders' small tool. Run it on the server:

    python -m app.founders invite "Priya"            a one-time invite link, good for 14 days
    python -m app.founders invites                   who has joined, and which invites are open
    python -m app.founders revoke "Priya"            close an unused invite
    python -m app.founders reset priya@example.com   a one-time password code, good until the end of tomorrow (UTC)
    python -m app.founders feedback                  the latest notes from the circle

Check a password request really came from that person before you send the code.
"""
from __future__ import annotations

import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.timeutil import utcnow
from app.db.models import Feedback, Invite, Player
from app.db.session import session_factory
from app.services import circle


def main(argv: list[str]) -> int:
    settings = get_settings()
    cmd, arg = (argv + ["", ""])[:2]
    with session_factory()() as db:
        if cmd == "invite" and arg.strip():
            code = circle.new_invite(db, arg)
            db.commit()
            print(f"Invite for {arg.strip()}: {code}")
            if settings.public_url:
                print(f"Link: {settings.public_url.rstrip('/')}/#invite={code}")
            print(f"It works once, for {circle.INVITE_DAYS} days. It isn't shown again.")
        elif cmd == "invites":
            for i in db.scalars(select(Invite).order_by(Invite.created_at)):
                state = "joined" if i.used_at else "closed" if i.revoked_at else "expired" if i.expires_at <= utcnow() else "open"
                print(f"{i.created_at:%d %b}  {state:8} {i.label or '(account deleted)'}")
        elif cmd == "revoke" and arg.strip():
            rows = db.scalars(select(Invite).where(Invite.label == arg.strip(), Invite.used_at.is_(None), Invite.revoked_at.is_(None))).all()
            for i in rows:
                i.revoked_at = utcnow()
            db.commit()
            print(f"Closed {len(rows)} invite(s) for {arg.strip()}.")
        elif cmd == "reset" and arg.strip():
            if not circle.reset_on(settings):
                print("Password codes are off here. Set PASSWORD_RESET_MODE=code first.")
                return 1
            code = circle.reset_code(db, settings, arg)
            if code is None:
                print("No account uses that email.")
                return 1
            print(f"Code: {code}\nIt works once, until the end of tomorrow (UTC).")
        elif cmd == "feedback":
            rows = db.execute(select(Feedback, Player.display_name).join(Player, Player.id == Feedback.player_id).order_by(Feedback.created_at.desc()).limit(50)).all()
            for f, name in rows:
                print(f"{f.created_at:%d %b %H:%M}  {name}  [{f.kind}, {f.screen}]\n  {f.note}\n")
            if not rows:
                print("No notes yet.")
        else:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
