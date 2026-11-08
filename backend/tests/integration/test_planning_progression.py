"""Planning and progression over simulated days (services called with an explicit `now`)."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select

from app.db import models as m
from app.services import planning, progression, quests

from .conftest import finish, make_quest, onboard, setup_player, skill_id

API = "/api/v1"
IST = ZoneInfo("Asia/Kolkata")
MONDAY = date(2026, 11, 9)


def at(day: date, hh=12, mm=0, tz=IST) -> datetime:
    return datetime.combine(day, time(hh, mm), tz).astimezone(timezone.utc)


def _player(db):
    return db.scalars(select(m.Player)).first()


def _ready(client):
    h = setup_player(client)
    onboard(client, h)
    return h


def _local_items(plan):
    out = []
    for i in plan.items:
        out.append((i.start_at.astimezone(IST), i.end_at.astimezone(IST), i.protected_block_label, i.role))
    return out


def test_plan_never_overlaps_protected_time_on_a_workday(client, db_factory):
    h = _ready(client)
    for title, attr, mins in [("Graph Gate", "wealth", 60), ("Index Autopsy", "wealth", 35), ("Read", "wisdom", 30),
                              ("Build", "contribution", 45)]:
        make_quest(client, h, title=title, attribute=attr, estimated_minutes=mins, minimum_minutes=15)
    make_quest(client, h, title="Tempo run", attribute="health", estimated_minutes=25, minimum_minutes=20, host_category="exercise")
    with db_factory() as db:
        p = _player(db)
        plan = planning.generate(db, p, at(MONDAY, 8))
        db.commit()
        blocks = {"Work": (time(10), time(19)), "Gym": (time(19, 30), time(20, 30)), "Dinner": (time(20, 45), time(21, 30))}
        for start, end, block, role in _local_items(plan):
            assert start.date() == MONDAY
            if block:
                b = blocks[block]
                assert b[0] <= start.time() and end.time() <= b[1]
            else:
                for label, (bs, be) in blocks.items():
                    assert end.time() <= bs or start.time() >= be, f"overlaps {label}"
                assert start.time() >= time(7) and end.time() <= time(23, 30)
        titles = {q.title for q in db.scalars(select(m.Quest).where(m.Quest.id.in_([i.quest_id for i in plan.items])))}
        assert "Build" not in titles                      # Contribution is Dormant
        assert "Tempo run" in titles
        assert sum(i.minutes for i in plan.items if i.protected_block_label is None) <= 110
        assert any(d["title"] == "Build" and "Dormant" in d["reason"] for d in plan.deferred)


def test_checkin_modes(client):
    h = _ready(client)
    for i in range(3):
        make_quest(client, h, title=f"Q{i}", estimated_minutes=40, minimum_minutes=15)
    low = client.post(f"{API}/checkin", json={"energy": "low", "focus_minutes": 45}, headers=h).json()
    assert low["mode"] in ("low_energy", "minimum") and all(i["minutes"] <= 20 for i in low["items"] if not i["protected_block"])
    minimum = client.post(f"{API}/checkin", json={"energy": "medium", "focus_minutes": 20}, headers=h).json()
    assert minimum["mode"] == "minimum" and all(i["role"] == "minimum_option" for i in minimum["items"])
    rest = client.post(f"{API}/checkin", json={"energy": "low", "mode": "rest"}, headers=h).json()
    assert rest["mode"] == "rest" and rest["items"] == []
    log = client.get(f"{API}/system-log", headers=h).json()
    assert {"plan_minimum", "plan_rest"} <= {e["code"] for e in log}


def test_replanning_keeps_done_quests_and_daily_clear(client, db_factory):
    h = _ready(client)
    q1 = make_quest(client, h, title="One", estimated_minutes=30, minimum_minutes=15)
    q2 = make_quest(client, h, title="Two", estimated_minutes=30, minimum_minutes=15)
    plan = client.get(f"{API}/plan/today", headers=h).json()
    core = [i["quest"]["id"] for i in plan["items"] if i["role"] == "core"]
    assert {q1["id"], q2["id"]} <= set(core)
    r1 = finish(client, h, core[0])
    assert r1["daily_clear"] is False
    plan = client.post(f"{API}/plan/today/generate", headers=h).json()
    assert any(i["quest"]["id"] == core[0] and i["quest"]["status"] == "done" for i in plan["items"])
    remaining = [i["quest"]["id"] for i in plan["items"] if i["role"] == "core" and i["quest"]["status"] == "planned"]
    for qid in remaining:
        last = finish(client, h, qid)
    assert last["daily_clear"] is True and last["bonuses"][0]["kind"] == "daily_clear"
    assert client.get(f"{API}/plan/today", headers=h).json()["daily_clear"] is True


def test_rollover_releases_quests_writes_patterns_and_no_backlog(client, db_factory):
    h = _ready(client)
    with db_factory() as db:
        p = _player(db)
        p.last_rollover_date = MONDAY
        db.commit()
    mine = make_quest(client, h, title="My quest", estimated_minutes=30, minimum_minutes=15)
    with db_factory() as db:
        p = _player(db)
        q = db.get(m.Quest, mine["id"])
        q.scheduled_date = MONDAY
        db.add(m.Quest(player_id=p.id, kind="side", title="Suggestion", attribute="health", difficulty=1, estimated_minutes=10,
                       minimum_minutes=5, scheduled_date=MONDAY, source="template"))
        # Monday: one core quest planned and cleared → discipline pattern; one honest not-cleared → accountability
        done = m.Quest(player_id=p.id, kind="daily", title="Done", attribute="wealth", difficulty=2, estimated_minutes=10,
                       minimum_minutes=5, scheduled_date=MONDAY, status="done", outcome="cleared")
        db.add(done)
        db.flush()
        plan = m.DailyPlan(player_id=p.id, local_date=MONDAY, mode="normal", budget_minutes=110, focus_minutes_planned=10,
                           generated_at=at(MONDAY, 8))
        plan.items.append(m.PlanItem(quest_id=done.id, role="core", start_at=at(MONDAY, 19), end_at=at(MONDAY, 19, 10),
                                     minutes=10, reason="x", position=0))
        db.add(plan)
        db.add(m.QuestFeedback(quest_id=done.id, player_id=p.id, outcome="not_cleared", actual_minutes=5, feel="too_hard",
                               engagement=2, local_date=MONDAY))
        db.commit()
    with db_factory() as db:
        p = _player(db)
        planning.ensure_rollover(db, p, at(MONDAY + timedelta(days=1), 7))
        planning.ensure_rollover(db, p, at(MONDAY + timedelta(days=1), 8))      # idempotent
        db.commit()
        assert db.get(m.Quest, mine["id"]).scheduled_date is None and db.get(m.Quest, mine["id"]).status == "planned"
        assert db.scalars(select(m.Quest).where(m.Quest.title == "Suggestion")).one().status == "expired"
        s = db.get(m.DaySummary, (p.id, MONDAY))
        assert (s.core_planned, s.core_cleared, s.honest_not_cleared) == (1, 1, 1)
        patterns = db.scalars(select(m.Evidence.idempotency_key).where(m.Evidence.kind == "pattern")).all()
        assert sorted(patterns) == ["pattern:accountability:2026-11-09", "pattern:discipline:2026-11-09"]
        assert p.last_rollover_date == MONDAY + timedelta(days=1)
        assert db.scalar(select(func.count()).select_from(m.ProgressSnapshot).where(m.ProgressSnapshot.local_date == MONDAY)) == 6


def test_recovery_after_a_gap(client, db_factory):
    h = _ready(client)
    for i in range(3):
        make_quest(client, h, title=f"Q{i}", estimated_minutes=40, minimum_minutes=20)
    with db_factory() as db:
        p = _player(db)
        p.last_rollover_date = MONDAY
        db.add(m.DaySummary(player_id=p.id, local_date=MONDAY - timedelta(days=1), core_planned=2, core_cleared=2, quests_recorded=2))
        db.commit()
    later = MONDAY + timedelta(days=4)
    with db_factory() as db:
        p = _player(db)
        planning.ensure_rollover(db, p, at(later, 7))
        plan = planning.generate(db, p, at(later, 8))
        db.commit()
        assert plan.mode == "recovery" and p.recovery_until == later + timedelta(days=2)
        assert len([i for i in plan.items if i.role == "core"]) == 1
        assert plan.focus_minutes_planned <= 45
        assert "Welcome back" in plan.notes[0]
        assert db.scalar(select(func.count()).select_from(m.PlanningDecision).where(m.PlanningDecision.code == "recovery_started")) == 1
    # coming back is Character evidence once the day closes with activity
    with db_factory() as db:
        p = _player(db)
        q = db.scalars(select(m.Quest).where(m.Quest.id.in_([i.quest_id for i in db.scalars(select(m.PlanItem))]))).first()
        db.add(m.QuestFeedback(quest_id=q.id, player_id=p.id, outcome="cleared", actual_minutes=20, feel="right", engagement=4,
                               local_date=later))
        db.commit()
        planning.ensure_rollover(db, p, at(later + timedelta(days=1), 7))
        db.commit()
        keys = set(db.scalars(select(m.Evidence.idempotency_key).where(m.Evidence.kind == "pattern")))
        assert f"pattern:resilience:{later.isoformat()}" in keys


def test_timezone_local_date_differs_from_utc(client, db_factory):
    h = setup_player(client, email="la@example.com", tz="America/Los_Angeles")
    onboard(client, h, timezone="America/Los_Angeles")
    make_quest(client, h)
    # 03:00 UTC on Tuesday is still Monday evening in Los Angeles
    now = datetime(2026, 11, 10, 3, 0, tzinfo=timezone.utc)
    with db_factory() as db:
        p = _player(db)
        plan = planning.generate(db, p, now)
        db.commit()
        assert plan.local_date == MONDAY


def test_skill_advances_on_evidence_and_development_rises(client, db_factory):
    h = _ready(client)
    graphs = skill_id(client, h, "wealth", "Graphs")
    with db_factory() as db:
        p = _player(db)
        for d in range(1, 5):   # four independent difficulty-3 solves on four earlier days
            day = date.today() - timedelta(days=d)
            db.add(m.Evidence(player_id=p.id, skill_id=graphs, kind="quest", occurred_at=at(day), local_date=day, outcome="cleared",
                              difficulty=3, help="none", idempotency_key=f"seed:{d}"))
        db.commit()
    q = make_quest(client, h, skill_id=graphs, difficulty=3)
    res = finish(client, h, q["id"], help="none")
    reached = [c["to"] for c in res["skill_changes"] if c["skill"] == "Graphs"]
    assert reached and reached[-1] == "Capable"
    assert res["progress"]["attributes"]["wealth"]["development"]["after"] >= res["progress"]["attributes"]["wealth"]["development"]["before"]
    detail = client.get(f"{API}/skills/{graphs}", headers=h).json()
    assert detail["state_name"] == "Capable" and detail["history"] and detail["next_rule"]["target"] == "Proven"
    ledger = client.get(f"{API}/xp-ledger", headers=h).json()["items"]
    assert any(e["key"].startswith("skill_advance:") for e in ledger)
    # a hint does not count toward Capable-level evidence and earns less XP
    q2 = make_quest(client, h, skill_id=graphs, difficulty=3, title="Again")
    r2 = finish(client, h, q2["id"], help="hint")
    assert r2["xp"]["amount"] < res["xp"]["amount"]          # hint multiplier and same-skill decay


def test_completion_is_all_or_nothing(client, db_factory, monkeypatch):
    h = _ready(client)
    q = make_quest(client, h)

    def boom(*a, **k):
        raise RuntimeError("injected failure")
    monkeypatch.setattr(progression, "check_achievements", boom)
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.post(f"{API}/quests/{q['id']}/complete", json={"outcome": "cleared", "actual_minutes": 30, "feel": "right",
                                                             "engagement": 4}, headers=h)
    assert r.status_code == 500
    monkeypatch.undo()
    assert client.get(f"{API}/quests/{q['id']}", headers=h).json()["status"] == "planned"
    with db_factory() as db:
        assert db.scalar(select(func.count()).select_from(m.XpLedger)) == 0
        assert db.scalar(select(func.count()).select_from(m.QuestFeedback)) == 0
        assert db.scalar(select(func.count()).select_from(m.Evidence)) == 0
    assert finish(client, h, q["id"])["xp"]["amount"] > 0     # and it still works afterwards


def test_adaptations_feed_the_next_plan(client, db_factory):
    h = _ready(client)
    graphs = skill_id(client, h, "wealth", "Graphs")
    a = make_quest(client, h, skill_id=graphs, estimated_minutes=30, minimum_minutes=15, title="A")
    b = make_quest(client, h, skill_id=graphs, estimated_minutes=30, minimum_minutes=15, title="B")
    finish(client, h, a["id"], feel="too_easy", help="none", actual_minutes=60)
    res = finish(client, h, b["id"], feel="too_easy", help="none", actual_minutes=60, blockers=["low_energy"],
                 outcome="partial")
    codes = {x["code"] for x in res["adaptations"]}
    assert "estimate_up" in codes and "lighter_tomorrow" in codes
    detail = client.get(f"{API}/skills/{graphs}", headers=h).json()
    assert detail["estimate_ratio"] > 1.5
    with db_factory() as db:
        p = _player(db)
        assert p.capacity_delta_minutes == -15 and p.capacity_delta_date is not None


def test_history_reflection_insights(client, db_factory):
    h = _ready(client)
    q = make_quest(client, h, title="Graph Gate")
    finish(client, h, q["id"], learning="Union-find detects cycles")
    today = client.get(f"{API}/plan/today", headers=h).json()["date"]
    refl = client.get(f"{API}/reflections/{today}", headers=h).json()
    assert refl["completed"][0]["title"] == "Graph Gate" and "Wealth" in refl["headline"]
    assert refl["learnings"] == ["Union-find detects cycles"]
    saved = client.put(f"{API}/reflections/{today}", json={"wins": "Showed up", "insight": "Mornings work"}, headers=h).json()
    assert saved["notes"]["wins"] == "Showed up"
    future = (date.fromisoformat(today) + timedelta(days=3)).isoformat()
    assert client.put(f"{API}/reflections/{future}", json={"wins": "x"}, headers=h).status_code == 400
    hist = client.get(f"{API}/progress/history", headers=h).json()
    assert hist["attributes"]["wealth"][-1]["xp"] > 0
    with db_factory() as db:
        p = _player(db)
        ap = db.get(m.AttributeProgress, (p.id, "connection"))
        ap.last_evidence_date = date.today() - timedelta(days=20)
        db.commit()
    found = client.get(f"{API}/insights", headers=h).json()
    neglect = [i for i in found if i["code"] == "neglected_attribute"]
    assert any(i["attribute"] == "connection" and "20 days" in i["explanation"] for i in neglect)
    assert all(i["attribute"] != "contribution" for i in neglect)                       # Dormant is never neglected
    key = next(i["key"] for i in neglect if i["attribute"] == "connection")
    assert client.post(f"{API}/insights/{key}/dismiss", headers=h).status_code == 204
    assert all(i["key"] != key for i in client.get(f"{API}/insights", headers=h).json())
    status = client.get(f"{API}/status", headers=h).json()
    assert status["recent_achievements"] and status["recent_changes"]
    changes = client.get(f"{API}/sync/changes?since=0", headers=h).json()
    assert changes["events"] and changes["last_seq"] >= changes["events"][-1]["seq"]
    later = client.get(f"{API}/sync/changes?since={changes['last_seq']}", headers=h).json()
    assert later["events"] == []
