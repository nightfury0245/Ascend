"""Sample accounts for user acceptance testing: `python -m app.uat_seed`. Refuses to run unless UAT_TOOLS is on.

Everything is made through the app's own services, one simulated day at a time, so the data is what real use would leave.
Run it again to start over: it replaces only the four sample accounts.
"""
from __future__ import annotations

import os
import sys

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.core.timeutil import utcnow
from app.db import models as m
from app.db.session import session_factory
from app.domain.enums import LANES
from app.services import goals, lanes, planning, players, quests, uat

TZ = "Asia/Kolkata"
STRONG = {"body": "focus", "mind": "maintain", "money": "maintain", "relationships": "grow", "work": "focus", "learning": "maintain"}
# title, lane, skill, minutes, touches, every n days
HABITS = (("Walk with a friend", "body", "endurance", 30, "relationships", 2), ("Finish the project update", "work", "communication", 45, None, 2),
          ("Call home", "relationships", "family", 10, None, 3), ("Play guitar for 20 minutes", "learning", "craft_hobbies", 20, None, 2),
          ("Phone away for one hour", "mind", "digital_balance", 60, None, 4), ("No impulse buy today", "money", "financial_discipline", 5, None, 5),
          ("Strength session", "body", "strength", 40, None, 4), ("Prepare for the interview", "work", "earning_power", 40, None, 3))
NOTES = {9: "Stayed back to help Ravi, even though I was tired.", 23: "Amma laughed the whole way through the call."}


def _account(db: Session, email: str, name: str, password: str) -> m.Player:
    db.execute(delete(m.Player).where(m.Player.email == email))
    p = m.Player(email=email, password_hash=hash_password(password), display_name=name, timezone=TZ)
    db.add(p)
    db.flush()
    return p


def _onboard(db: Session, p: m.Player, priorities: dict, minutes: int, star: str = "") -> None:
    players.complete_onboarding(db, p, {
        "display_name": p.display_name, "timezone": TZ, "north_star": {"statement": star} if star else None, "priorities": priorities,
        "capacity": {"weekday_minutes": minutes, "weekend_minutes": minutes, "wake_time": "07:00", "sleep_time": "23:30", "preferred_window": "any"},
        "protected_blocks": [], "development_areas": [], "goals": []})
    p.activation_stage = "activated"
    db.flush()


def _skill(db: Session, p: m.Player, lane: str, key: str) -> str:
    return str(db.scalar(select(m.Skill.id).where(m.Skill.player_id == p.id, m.Skill.attribute == lane, m.Skill.key == key)))


def _do(db: Session, p: m.Player, title: str, lane: str, skill: str, minutes: int, touches: str | None = None, note: str | None = None, goal: dict | None = None) -> None:
    ms = next((x for x in goal["milestones"] if not x["done_at"]), None) if goal else None
    q = quests.create(db, p, {"kind": "daily", "title": title, "attribute": lane, "skill_id": _skill(db, p, lane, skill), "estimated_minutes": minutes,
                              "minimum_minutes": min(5, minutes), "difficulty": 2, "touches": touches, "goal_id": goal["id"] if goal else None,
                              "milestone_id": ms["id"] if ms else None, "completion_criteria": [], "priority": "medium"})
    quests.complete(db, p, q["id"], {"outcome": "cleared", "actual_minutes": minutes, "feel": "right", "engagement": 4, "help": "none", "blockers": [],
                                     "learning": None, "reflection": note}, None)


def _live(db: Session, p: m.Player, days: int, goal: dict | None = None) -> None:
    for d in range(days):
        if d % 11 != 7:                                            # a day off now and then, like real life
            for i, (title, lane, skill, minutes, touches, every) in enumerate(HABITS):
                if (d + i) % every == 0:
                    _do(db, p, title, lane, skill, minutes, touches, NOTES.get(d) if i == 0 or (d + 1) % HABITS[0][5] == 0 else None, goal if goal and skill == "craft_hobbies" else None)
        uat.skip_ahead(db, p, 1)
        db.expire_all()


def new(db: Session, pw: str) -> None:
    _account(db, "new@example.com", "Asha", pw)


def asha(db: Session, pw: str) -> None:
    """Five weeks in: an ordinary day, a path with dates, a kept moment and a title."""
    p = _account(db, "asha@example.com", "Asha", pw)
    _onboard(db, p, STRONG, 60)
    g = goals.create_goal(db, p, {"title": "Play three songs for my family", "attribute": "learning", "skill_key": "craft_hobbies", "priority": "high",
                                  "milestones": ["Play one song from start to end", "Learn a second song", "Play all three without stopping", "Play for my family"],
                                  "milestone_minutes": [60, 540, 780, 240]})
    _live(db, p, 34, g)
    goals.update_milestone(db, p, g["milestones"][0]["id"], None, True)
    for title, lane, key, steps in (("Ship the new onboarding", "work", "creation", ["Talk to five users", "Write the plan", "Build the first version", "Release it"]),
                                    ("Run 5 km without stopping", "body", "endurance", ["Run 1 km", "Run 3 km", "Run 5 km"])):
        made = goals.create_goal(db, p, {"title": title, "attribute": lane, "skill_key": key, "milestones": steps, "milestone_minutes": [120, 300, 480, 480][:len(steps)]})
        goals.update_milestone(db, p, made["milestones"][0]["id"], None, True)
    p.title = next((a["title"] for a in reversed(_titles(db, p)) if a["code"] in ("keeper_of_word", "steady_flame")), p.title)
    for title, lane, skill, minutes, touches in (("Walk with a friend", "body", "endurance", 30, "relationships"), ("Finish the project update", "work", "communication", 45, None)):
        q = quests.create(db, p, {"kind": "main" if lane == "work" else "daily", "title": title, "attribute": lane, "skill_id": _skill(db, p, lane, skill),
                                  "estimated_minutes": minutes, "minimum_minutes": 10, "touches": touches, "difficulty": 2,
                                  "description": "Ask someone along and walk at a pace where you can still talk." if lane == "body" else "One page: what changed, what’s next, and what you need from others.",
                                  "completion_criteria": ["Walked about 30 minutes", "Someone came with you, or joined by phone"] if lane == "body" else ["The page is written", "It’s sent"]})
        planning.add_to_today(db, p, quests.owned(db, m.Quest, q["id"], p.id, "Quest").id)
    for title, lane in (("Paint a postcard", "learning"), ("Visit the science museum", "relationships")):
        quests.create(db, p, {"kind": "side", "title": title, "attribute": lane, "estimated_minutes": 30, "in_library": True})
    lanes.weekly_check(db, p, planning.local_date(TZ))


def _titles(db: Session, p: m.Player) -> list[dict]:
    from app.services.progression import achievements_view
    return achievements_view(db, p.id)


def drift(db: Session, pw: str) -> None:
    """Work is Strong, but guitar is winning. Ascend makes the way back small."""
    p = _account(db, "drift@example.com", "Asha", pw)
    _onboard(db, p, {k: "maintain" for k in LANES} | {"work": "focus"}, 45)
    quests.create(db, p, {"kind": "main", "title": "Finish the project update", "attribute": "work", "skill_id": _skill(db, p, "work", "communication"),
                          "description": "One page: what changed, what’s next, and what you need from others.", "estimated_minutes": 45, "minimum_minutes": 10})
    for d in range(9):
        if d % 2 == 0:
            _do(db, p, "Play guitar for 20 minutes", "learning", "craft_hobbies", 20)
        uat.skip_ahead(db, p, 1)
        db.expire_all()
    _do(db, p, "Play guitar for 20 minutes", "learning", "craft_hobbies", 20)


def five(db: Session, pw: str) -> None:
    """A Player from the five-lane app, on the day after the update."""
    p = _account(db, "five@example.com", "Asha", pw)
    _onboard(db, p, STRONG, 60, "Be a calmer parent.")
    for d in range(16):
        for i, (title, lane, skill, minutes) in enumerate((("Strength session", "body", "strength", 40), ("Study for the exam", "learning", "knowledge", 30),
                                                           ("Walk", "body", "endurance", 25), ("Work it out on paper", "learning", "critical_thinking", 20),
                                                           ("Ten quiet minutes", "mind", "mental_wellbeing", 10), ("Finish the project update", "work", "communication", 45))):
            if (d + i) % 3 == 0:
                _do(db, p, title, lane, skill, minutes)
        uat.skip_ahead(db, p, 1)
        db.expire_all()
    for lane, key, to, why in (("mind", "mental_wellbeing", "body", "Mind is the new home for mood, stress and focus."),
                               ("learning", "knowledge", "work", "Learning is the new home for study and reading."),
                               ("learning", "critical_thinking", "work", "It sits beside Knowledge in Learning.")):
        sid = _skill(db, p, lane, key)
        lanes.move(db, p, sid, to)                                 # back to where the five-lane app kept it
        db.add(m.LaneSuggestion(player_id=p.id, kind="refile", attribute=to, skill_id=quests.uuid.UUID(sid), proposal={"to": lane}, reason=why, rule_version="uat"))
    db.execute(delete(m.LaneMove).where(m.LaneMove.player_id == p.id))
    ap = db.get(m.AttributeProgress, (p.id, "body"))
    db.add(m.LaneArchive(player_id=p.id, table_name="attribute_progress", rows=[
        {"player_id": str(p.id), "attribute": k, "xp": int(ap.xp * part), "level": 1, "development_score": 0, "updated_at": utcnow().isoformat()} for k, part in (("workout", 0.55), ("health", 0.3))]))
    p.lanes_upgrade_seen_at = None


def main() -> int:
    s = get_settings()
    password = os.environ.get("UAT_PASSWORD", "")
    if not s.uat_tools or s.is_production:
        print("Refusing to run: UAT_TOOLS is off or this is production.", file=sys.stderr)
        return 1
    if len(password) < 8:
        print("Set UAT_PASSWORD (at least 8 characters) for the sample accounts.", file=sys.stderr)
        return 1
    factory = session_factory()
    for make in (new, asha, drift, five):
        with factory() as db:
            make(db, password)
            db.commit()
        print(f"ready: {make.__name__}@example.com")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
