"""Act I: one obvious first mission, honest receipt, and a privacy-bounded event ledger."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import text

from .conftest import finish, make_quest, onboard, setup_player

API = "/api/v1"
SESSION = str(uuid.uuid4())


def _ev(name, seq, screen="status", **kw):
    return {"event_id": str(uuid.uuid4()), "session_id": SESSION, "sequence": seq,
            "occurred_at": datetime.now(timezone.utc).isoformat(), "event_name": name, "screen_id": screen,
            "result": "shown", **kw}


def _ready(client):
    h = setup_player(client)
    onboard(client, h)
    return h


def _stage(client, h):
    act = client.get(f"{API}/status", headers=h).json()["activation"]
    return act and act["stage"]


def test_first_session_journey(client, engine, planning_morning):
    h = _ready(client)
    act = client.get(f"{API}/status", headers=h).json()["activation"]
    # Career is the Focus lane: it opens with its scan card, never a setup quest. Money is Dormant, never offered.
    assert act["stage"] == "initialized" and act["quest"] is None
    assert act["scan"]["lane"] == "career" and act["scan"]["title"] == "Scan your Career"
    assert act["mission"]["lane"] == "workout" and [a["lane"] for a in act["alternatives"]] == ["health", "relationships"]
    assert "Name your next skill" not in str(act)
    assert act["mission"]["minutes"] <= 10 and act["mission"]["fallback"] and act["mission"]["why"]

    assert client.post(f"{API}/interactions", json=_ev("activation.landing_viewed", 1), headers=h).json()["stage"] == "activation_landing_seen"
    client.post(f"{API}/interactions", json=_ev("activation.primary_cta_impressed", 2, cta_id="start_mission"), headers=h)

    # take the Workout mission instead of the scan, then start
    ev = _ev("activation.alternative_selected", 3, screen="activation", cta_id="choose_alternative", result="accepted",
             reason_code="different_lane", context={"lane": "workout"})
    r = client.post(f"{API}/activation/mission", json={"lane": "workout", "event": ev}, headers=h)
    assert r.status_code == 200, r.text
    quest = r.json()["quest"]
    assert quest["attribute"] == "workout" and quest["source"] == "system" and r.json()["activation"]["stage"] == "mission_selected"
    # a retried tap returns the same quest, never a second one
    again = client.post(f"{API}/activation/mission", json={"lane": "workout", "event": ev}, headers=h).json()
    assert again["quest"]["id"] == quest["id"]
    today = client.get(f"{API}/status", headers=h).json()["today"]["items"]
    assert any(i["quest"]["id"] == quest["id"] for i in today)

    # server facts move the stage even without client events
    assert client.post(f"{API}/quests/{quest['id']}/start", headers=h).status_code == 200
    assert _stage(client, h) == "quest_started"
    receipt = finish(client, h, quest["id"], actual_minutes=6, outcome="partial", blockers=["not_enough_time"])
    assert receipt["xp"]["amount"] > 0
    assert _stage(client, h) == "outcome_recorded"
    sub = {"subject_type": "quest", "subject_id": quest["id"]}
    assert client.post(f"{API}/interactions", json=_ev("reward.receipt_viewed", 4, screen="quest_reward", **sub),
                       headers=h).json()["stage"] == "receipt_seen"

    # after the receipt: add the next mission, which finishes Act I
    nxt = client.post(f"{API}/activation/mission", headers=h, json={"lane": "health", "event": _ev(
        "activation.primary_cta_activated", 5, screen="activation", cta_id="next_mission", result="accepted")}).json()
    assert nxt["quest"]["attribute"] == "health" and nxt["activation"] is None
    assert client.get(f"{API}/status", headers=h).json()["activation"] is None
    r = client.post(f"{API}/activation/mission", headers=h, json={"lane": "health", "event": _ev("activation.primary_cta_activated", 6)})
    assert r.status_code == 409

    with engine.connect() as c:
        rows = c.execute(text("SELECT event_name, stage_before, stage_after FROM interaction_events ORDER BY sequence")).all()
    assert [r[0] for r in rows] == ["activation.landing_viewed", "activation.primary_cta_impressed",
                                    "activation.alternative_selected", "reward.receipt_viewed", "activation.primary_cta_activated"]
    assert rows[-1][2] == "activated"


def test_changing_lane_cancels_the_unstarted_mission(client):
    h = _ready(client)
    r = client.post(f"{API}/activation/mission", headers=h, json={"lane": "career", "event": _ev(
        "activation.primary_cta_activated", 9, cta_id="start_mission", result="accepted")})
    assert r.status_code == 400 and "Career Scan" in r.json()["error"]["message"]   # no setup quest for Career
    first = client.post(f"{API}/activation/mission", headers=h, json={"lane": "workout", "event": _ev(
        "activation.primary_cta_activated", 1, cta_id="start_mission", result="accepted")}).json()["quest"]
    second = client.post(f"{API}/activation/mission", headers=h, json={"lane": "health", "event": _ev(
        "activation.alternative_selected", 2, cta_id="choose_alternative", result="accepted")}).json()["quest"]
    assert second["id"] != first["id"]
    assert client.get(f"{API}/quests/{first['id']}", headers=h).json()["status"] == "cancelled"
    r = client.post(f"{API}/activation/mission", headers=h, json={"lane": "money", "event": _ev("activation.alternative_selected", 3)})
    assert r.status_code == 400   # Money is Dormant


def test_exit_without_penalty_and_other_quests_dont_count(client):
    h = _ready(client)
    other = make_quest(client, h)
    client.post(f"{API}/quests/{other['id']}/start", headers=h)
    finish(client, h, other["id"])
    assert _stage(client, h) == "initialized"   # only the Act I quest moves the journey
    r = client.post(f"{API}/interactions", headers=h, json=_ev("quest.outcome_recorded", 1, subject_type="quest", subject_id=other["id"]))
    assert r.json()["stage"] == "initialized"
    r = client.post(f"{API}/interactions", headers=h, json=_ev("activation.exited", 2, cta_id="exit_tutorial", result="dismissed",
                                                               reason_code="know_the_app"))
    assert r.json()["stage"] == "exited" and client.get(f"{API}/status", headers=h).json()["activation"] is None


def test_ledger_rejects_unknown_names_free_text_and_replays(client):
    h = _ready(client)
    assert client.post(f"{API}/interactions", headers=h, json=_ev("page.click", 1)).status_code == 422
    assert client.post(f"{API}/interactions", headers=h, json=_ev("activation.landing_viewed", 1, note="hi")).status_code == 422
    assert client.post(f"{API}/interactions", headers=h,
                       json=_ev("activation.landing_viewed", 1, context={"goal_text": "get rich"})).status_code == 400
    ev = _ev("activation.landing_viewed", 1)
    assert client.post(f"{API}/interactions", headers=h, json=ev).json()["duplicate"] is False
    assert client.post(f"{API}/interactions", headers=h, json=ev).json()["duplicate"] is True
    clash = _ev("activation.lane_explained", 1)   # new id, reused sequence number
    assert client.post(f"{API}/interactions", headers=h, json=clash).status_code == 409


def test_migration_0003_is_reversible_and_marks_existing_players(client, engine):
    from alembic import command

    from .test_core_lanes_migration import _cfg
    h = _ready(client)
    q = make_quest(client, h)
    client.post(f"{API}/quests/{q['id']}/start", headers=h)
    finish(client, h, q["id"], feel_explicit=False, engagement_explicit=False)
    cfg = _cfg()
    try:
        command.downgrade(cfg, "0002")
        with engine.connect() as c:
            assert c.execute(text("SELECT to_regclass('interaction_events')")).scalar() is None
            assert c.execute(text("SELECT count(*) FROM quests")).scalar() == 1   # data kept
        command.upgrade(cfg, "head")
        with engine.connect() as c:   # a player who already cleared a quest never sees Act I
            assert c.execute(text("SELECT activation_stage FROM players")).scalar() == "activated"
    finally:
        command.upgrade(cfg, "head")


def test_act1_quest_alone_is_not_a_daily_clear_and_logged_minutes_count(client, engine, planning_morning):
    h = _ready(client)
    quest = client.post(f"{API}/activation/mission", headers=h, json={"lane": "workout", "event": _ev(
        "activation.primary_cta_activated", 1, cta_id="start_mission", result="accepted")}).json()["quest"]
    with engine.begin() as c:   # the case seen on the demo: after the replan, the Act I quest is the only core item
        c.execute(text("DELETE FROM plan_items WHERE quest_id <> :q"), {"q": quest["id"]})
        c.execute(text("UPDATE plan_items SET role = 'core'"))
    client.post(f"{API}/quests/{quest['id']}/start", headers=h)
    r = finish(client, h, quest["id"], actual_minutes=1)
    assert r["daily_clear"] is False and all(b["kind"] == "first_clear" for b in r["bonuses"])
    assert "first_daily_clear" not in [a["code"] for a in r["achievements"]]
    today = client.get(f"{API}/status", headers=h).json()["today"]
    assert today["daily_clear"] is False
    done = next(i for i in today["items"] if i["quest"]["id"] == quest["id"])
    assert done["quest"]["actual_minutes"] == 1
