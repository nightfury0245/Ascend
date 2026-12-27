from datetime import timedelta
from uuid import UUID

import pytest
from sqlalchemy import func, select, update

from app.core.timeutil import local_date, utcnow
from app.db import models as m
from app.services import planning, returning
from .conftest import finish, make_quest, onboard, setup_player

A = "/api/v1"


@pytest.fixture
def h(client):
    h = setup_player(client); onboard(client, h)
    return h


def get(client, h, path="/status"):
    r = client.get(A + path, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def act_one_done(db_factory):
    with db_factory() as db:
        db.execute(update(m.Player).values(activation_stage="activated")); db.commit()


def move_activity_back(db_factory, days):
    """Pretend everything recorded so far happened this many days ago."""
    with db_factory() as db:
        p = db.scalar(select(m.Player))
        p.onboarding_completed_at -= timedelta(days=60)
        db.execute(update(m.QuestFeedback).values(local_date=m.QuestFeedback.local_date - days))
        db.commit()


def counts(db):
    return [db.scalar(select(func.count()).select_from(t)) for t in (m.Quest, m.DailyPlan, m.DaySummary, m.Event, m.PlanningDecision, m.XpLedger)]


def test_a_day_counts_once_and_only_ever_adds_up(client, h):
    assert get(client, h)["days_shown_up"] == 0
    finish(client, h, make_quest(client, h)["id"], outcome="not_cleared", blockers=["not_enough_time"])
    finish(client, h, make_quest(client, h, title="Too short")["id"], actual_minutes=1)
    assert get(client, h)["days_shown_up"] == 1        # a short one still counts as showing up
    for t in ("One", "Two"):
        finish(client, h, make_quest(client, h, title=t)["id"])
    s = get(client, h)
    assert s["days_shown_up"] == 1 and "streak" not in s and s["emblem"] == {"stage": 1}


def test_a_break_rests_plans_prompts_and_warnings_and_can_end_any_time(client, h, db_factory):
    act_one_done(db_factory)
    q = make_quest(client, h)
    for _ in range(2):
        assert client.put(A + "/break", headers=h, json={"days": 7}).status_code == 204
    s = get(client, h)
    assert s["break"]["ends_on"] == (local_date("Asia/Kolkata") + timedelta(days=6)).isoformat()
    assert s["today"]["mode"] == "rest" and s["system_messages"] == [] and s["tomorrow_ready"] is False
    ask = lambda trigger: client.post(f"{A}/quests/{q['id']}/support", headers=h, json={"trigger": trigger, "available_minutes": 60}).json()["action"]
    assert ask("entry") == "none" and ask("stuck") == "guided_example"
    with db_factory() as db:
        from app.core.config import Settings
        from app.services import voice
        assert db.scalar(select(func.count()).select_from(m.Break)) == 1
        assert voice.reason(db, db.scalar(select(m.Player)), Settings()) == "on_break"
    assert len(get(client, h, "/me/export")["breaks"]) == 1
    for _ in range(2):
        assert client.delete(A + "/break", headers=h).status_code == 204
    s = get(client, h)
    assert s["break"] is None and s["today"]["mode"] != "rest" and s["welcome_back"] is None
    assert client.put(A + "/break", headers=h, json={"days": 5}).status_code == 422


def test_after_a_break_nothing_is_lost_recovery_stays_off_and_welcome_back_shows_once(client, h, db_factory):
    act_one_done(db_factory)
    finish(client, h, make_quest(client, h)["id"])
    make_quest(client, h, title="Small one", minimum_minutes=5, scheduled_date=None)
    move_activity_back(db_factory, 6)
    with db_factory() as db:
        p, today = db.scalar(select(m.Player)), local_date("Asia/Kolkata")
        db.add(m.Break(player_id=p.id, starts_on=today - timedelta(days=5), ends_on=today - timedelta(days=1)))
        db.add(m.DaySummary(player_id=p.id, local_date=today - timedelta(days=6), quests_recorded=1))
        db.commit()
    assert client.post(A + "/plan/today/generate", headers=h).json()["mode"] != "recovery"
    s = get(client, h)
    assert s["days_shown_up"] == 1 and "quest" in s["welcome_back"]
    assert client.post(A + "/insights/welcome_back/dismiss", headers=h).status_code == 204
    assert get(client, h)["welcome_back"] is None


@pytest.mark.parametrize("away,shown", [(2, False), (13, False), (14, True)])
def test_welcome_back_after_fourteen_days_away(client, h, db_factory, away, shown):
    act_one_done(db_factory)
    finish(client, h, make_quest(client, h)["id"])
    move_activity_back(db_factory, away)
    assert (get(client, h)["welcome_back"] is not None) is shown


def test_tomorrow_preview_saves_nothing_and_a_kept_quest_is_in_tomorrows_plan(client, h, db_factory):
    act_one_done(db_factory)
    get(client, h)
    with db_factory() as db:
        before, rolled = counts(db), db.scalar(select(m.Player.last_rollover_date))
    offer = get(client, h, "/plan/tomorrow")
    with db_factory() as db:
        assert counts(db) == before and db.scalar(select(m.Player.last_rollover_date)) == rolled
    assert offer == get(client, h, "/plan/tomorrow") and not offer["kept"] and 1 <= len(offer["options"]) <= 3
    assert client.put(A + "/plan/tomorrow", headers=h, json={"ref": "template:nope"}).status_code == 409
    pick = offer["options"][-1]
    for _ in range(2):  # a retry keeps the same quest
        r = client.put(A + "/plan/tomorrow", headers=h, json={"ref": pick["ref"]}).json()
        assert r["kept"] and r["options"][0]["title"] == pick["title"]
    with db_factory() as db:
        p, tomorrow = db.scalar(select(m.Player)), utcnow() + timedelta(days=1)
        planning.ensure_rollover(db, p, tomorrow)
        plan = planning.today_plan(db, p, tomorrow)
        assert r["options"][0]["ref"] in [i["quest"]["id"] for i in plan["items"]]
        planning.ensure_rollover(db, p, tomorrow + timedelta(days=1))
        q = db.get(m.Quest, UUID(r["options"][0]["ref"]))
        assert q.status == ("planned" if q.source == "user" else "expired") and q.scheduled_date != local_date("Asia/Kolkata", tomorrow + timedelta(days=1))


def test_a_day_with_no_focus_time_closes_as_rest(client, h, db_factory):
    with db_factory() as db:
        p, day = db.scalar(select(m.Player)), local_date("Asia/Kolkata") - timedelta(days=3)
        assert planning.day_activity(db, p.id, day).rest is False
        cap = db.get(m.Capacity, p.id); cap.weekday_minutes = cap.weekend_minutes = 0
        assert planning.day_activity(db, p.id, day).rest is True
        assert returning.on_break(db, p) is False


def test_week_review_and_goal_recap_come_from_records(client, h):
    g = get(client, h, "/goals")[0]
    finish(client, h, make_quest(client, h, goal_id=g["id"])["id"], actual_minutes=40)
    finish(client, h, make_quest(client, h, title="Hard one", goal_id=g["id"])["id"], outcome="not_cleared", actual_minutes=10, blockers=["not_enough_time"])
    make_quest(client, h, title="Next up", goal_id=g["id"])
    today = local_date("Asia/Kolkata")
    w = get(client, h, f"/reviews/week/{today}")
    assert (w["cleared"], w["not_cleared"], w["minutes"], w["days_shown_up"], w["moved"]) == (1, 1, 50, 1, ["Graph Gate"])
    assert {"attribute": "work", "minutes": 50, "previous": 0, "touches": 0} in w["lanes"] and w["blockers"] == [{"key": "not_enough_time", "count": 1}]
    nxt = get(client, h, f"/reviews/week/{today + timedelta(days=7)}")
    assert nxt["minutes"] == 0 and {"attribute": "work", "minutes": 0, "previous": 50, "touches": 0} in nxt["lanes"]
    r = get(client, h, f"/goals/{g['id']}/recap")
    assert (r["minutes"], r["next_quest"], r["next_milestone"]) == (50, "Next up", "Foundations")
