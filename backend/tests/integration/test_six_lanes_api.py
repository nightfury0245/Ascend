"""Six lanes end to end through the API: strengths, weekly quests, moves, the library, the way back, the path and character."""
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from app.core.timeutil import local_date
from app.db import models as m
from app.domain.enums import LANES
from app.services import uat

from .conftest import ONBOARDING, finish, make_quest, onboard, setup_player, skill_id

API = "/api/v1"
LIGHT = {k: "maintain" for k in LANES}
BARE = {"display_name": "Asha", "timezone": "Asia/Kolkata", "priorities": LIGHT,
        "capacity": {"weekday_minutes": 40, "weekend_minutes": 60, "wake_time": "07:00", "sleep_time": "23:30", "preferred_window": "any"}}
BLAME = ("overdue", "missed", "neglect", "behind", "backlog", "gone quiet", "been quiet", "fewer than", "not clear", "failed", "stalled", "lost", "streak")


def start(client, **over):
    h = setup_player(client)
    r = client.post(f"{API}/onboarding/complete", json=BARE | over, headers=h)
    assert r.status_code == 201, r.text
    return h


def get(client, h, path="/status"):
    r = client.get(API + path, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def days_later(db_factory, n=1):
    with db_factory() as db:
        p = db.scalar(select(m.Player))
        for step in [7] * (n // 7) + [1] * (n % 7):
            uat.skip_ahead(db, p, step)
        db.commit()


def act_one_done(db_factory):
    with db_factory() as db:
        db.execute(update(m.Player).values(activation_stage="activated"))
        db.commit()


# ---------------------------------------------------------------- onboarding and strengths

def test_onboarding_needs_no_north_star_and_everything_starts_light(client, db_factory):
    h = start(client)
    s = get(client, h)
    assert s["north_star"] is None and s["lanes_upgrade"] is None and len(s["radar"]) == 6
    assert all(r["strength"] == "Light" and r["reach"] >= 0.3 for r in s["radar"])
    act_one_done(db_factory)
    s = get(client, h)
    today, week = {i["quest"]["attribute"] for i in s["today"]["items"]}, {q["attribute"] for q in s["today"]["week"]}
    assert len(s["today"]["items"]) <= 1 and today | week == set(LANES)           # each lane gets one small quest this week
    assert all(q["estimated_minutes"] <= 15 for q in s["today"]["week"])
    before = sorted(q["id"] for q in s["today"]["week"])
    assert sorted(q["id"] for q in get(client, h)["today"]["week"]) == before     # asking again adds nothing


def test_every_lane_can_be_strong_and_resting_keeps_what_was_built(client):
    h = start(client, priorities={k: "focus" for k in LANES})
    a = get(client, h, "/attributes")
    assert {x["weekly_target_minutes"] for x in a} == {55} and all(x["strength"] == "Strong" for x in a)
    q = make_quest(client, h, attribute="mind")
    finish(client, h, q["id"])
    before = next(x for x in get(client, h, "/attributes") if x["key"] == "mind")
    r = client.patch(f"{API}/attributes/mind", json={"priority": "dormant"}, headers=h).json()
    assert r["strength"] == "Resting" and r["weekly_target_minutes"] == 0 and (r["xp"], r["reach"]) == (before["xp"], before["reach"])


def test_reach_never_falls_with_time_away(client, db_factory):
    h = start(client)
    finish(client, h, make_quest(client, h, attribute="body")["id"])
    first = {r["attribute"]: r["reach"] for r in get(client, h)["radar"]}
    days_later(db_factory, 20)
    later = {r["attribute"]: r["reach"] for r in get(client, h)["radar"]}
    assert all(later[k] >= first[k] >= 0.3 for k in LANES)


# ---------------------------------------------------------------- moving a skill

def test_a_moved_skill_takes_everything_with_it_and_undo_is_exact(client, db_factory):
    h = start(client)
    sid = client.post(f"{API}/skills", json={"attribute": "work", "name": "Guitar"}, headers=h).json()["id"]
    child = client.post(f"{API}/skills", json={"attribute": "work", "name": "Fingerpicking", "parent_id": sid}, headers=h).json()["id"]
    q = make_quest(client, h, attribute="work", skill_id=child, touches="learning")
    finish(client, h, q["id"])
    lanes = lambda: {a["key"]: a["xp"]["total"] if isinstance(a["xp"], dict) else a["xp"] for a in get(client, h, "/attributes")}  # noqa: E731
    before, total = lanes(), get(client, h)["player"]["xp"]["total"]
    r = client.post(f"{API}/lanes/moves", json={"skill_id": sid, "to": "learning"}, headers=h)
    assert r.status_code == 201 and r.json()["from"] == "work"
    after = lanes()
    assert after["learning"] == before["work"] and after["work"] == 0 and get(client, h)["player"]["xp"]["total"] == total
    moved = get(client, h, f"/quests/{q['id']}")
    assert moved["attribute"] == "learning" and moved["touches"] is None           # a lane can't touch itself
    assert get(client, h, "/attributes/learning")["moves"][0]["move_id"] == r.json()["move_id"]
    assert client.post(f"{API}/lanes/moves", json={"skill_id": child, "to": "body"}, headers=h).status_code == 400
    assert client.post(f"{API}/lanes/moves", json={"skill_id": sid, "to": "learning"}, headers=h).status_code == 400
    for _ in range(2):
        assert client.delete(f"{API}/lanes/moves/{r.json()['move_id']}", headers=h).json()["undone"] is True
    assert lanes() == before and get(client, h, f"/quests/{q['id']}")["touches"] == "learning"
    a = client.post(f"{API}/lanes/moves", json={"skill_id": sid, "to": "learning"}, headers=h).json()
    client.post(f"{API}/lanes/moves", json={"skill_id": sid, "to": "mind"}, headers=h)
    assert client.delete(f"{API}/lanes/moves/{a['move_id']}", headers=h).json()["error"]["code"] == "move_superseded"


def test_nobody_can_touch_another_players_lanes(client, db_factory):
    h = start(client)
    sid = skill_id(client, h, "work", "Creation")
    move = client.post(f"{API}/lanes/moves", json={"skill_id": sid, "to": "learning"}, headers=h).json()["move_id"]
    goal = client.post(f"{API}/goals", json={"title": "G", "attribute": "work"}, headers=h).json()["id"]
    quest = make_quest(client, h, attribute="work")["id"]
    from app.core.security import hash_password
    with db_factory() as db:
        db.add(m.Player(email="other@example.com", password_hash=hash_password("correct horse battery"), display_name="Other", timezone="UTC"))
        db.commit()
    r = client.post(f"{API}/auth/login", json={"email": "other@example.com", "password": "correct horse battery"})
    o = {"Authorization": f"Bearer {r.json()['access_token']}"}
    client.post(f"{API}/onboarding/complete", json=BARE, headers=o)
    calls = [client.post(f"{API}/lanes/moves", json={"skill_id": sid, "to": "mind"}, headers=o), client.delete(f"{API}/lanes/moves/{move}", headers=o),
             client.get(f"{API}/goals/{goal}/path", headers=o), client.put(f"{API}/goals/{goal}/path", json={"pace": "more"}, headers=o),
             client.post(f"{API}/quests/{quest}/when", json={"when": "library"}, headers=o), client.post(f"{API}/quests/{quest}/not-today", headers=o)]
    assert [c.status_code for c in calls] == [404] * 6


def test_lane_suggestion_for_a_title(client):
    h = start(client, priorities=LIGHT | {"money": "focus"})
    say = lambda t: client.post(f"{API}/lanes/suggest", json={"title": t}, headers=h).json()  # noqa: E731
    assert say("Evening yoga")["attribute"] == "body" and say("Call mom")["attribute"] == "relationships"
    assert say("Xyzzy") == {"attribute": "money", "reason": "your strongest lane", "source": "rules", "skill": None}
    assert say("practice guitar")["skill"]["name"] == "Craft & Hobbies" and say("Evening yoga")["skill"]["name"] == "Mobility"


# ---------------------------------------------------------------- today, another day, the library

def test_a_quest_can_go_to_the_library_and_back_without_a_trace(client, db_factory):
    h = start(client, priorities=LIGHT | {"work": "focus"})
    act_one_done(db_factory)
    get(client, h)
    q = client.post(f"{API}/quests", json={"title": "Paint a postcard", "attribute": "learning", "estimated_minutes": 20, "in_library": True}, headers=h).json()
    today = lambda: get(client, h)["today"]  # noqa: E731
    seen = lambda t: [i["quest"]["id"] for i in t["items"]] + [x["id"] for x in t["week"]]  # noqa: E731
    assert q["in_library"] and q["id"] not in seen(today())
    client.post(f"{API}/plan/today/generate", headers=h)
    assert q["id"] not in seen(today())
    r = client.post(f"{API}/quests/{q['id']}/when", json={"when": "today"}, headers=h).json()
    assert r["minutes_today"] >= 20
    client.post(f"{API}/plan/today/generate", headers=h)
    item = next(i for i in today()["items"] if i["quest"]["id"] == q["id"])      # a Light lane, but the Player asked for it
    assert item["reason"] == "You added this for today."
    day = (local_date("Asia/Kolkata") + timedelta(days=2)).isoformat()
    for _ in range(5):
        r = client.post(f"{API}/quests/{q['id']}/when", json={"when": "date", "day": day}, headers=h).json()
        client.post(f"{API}/quests/{q['id']}/when", json={"when": "library"}, headers=h)
    assert r["scheduled_date"] == day and r["reschedule_count"] == 0 and q["id"] not in seen(today())
    past = (local_date("Asia/Kolkata") - timedelta(days=1)).isoformat()
    assert client.post(f"{API}/quests/{q['id']}/when", json={"when": "date", "day": past}, headers=h).status_code == 400
    assert client.post(f"{API}/quests", json={"title": "Both", "attribute": "work", "estimated_minutes": 5, "in_library": True, "scheduled_date": day}, headers=h).status_code == 400
    r = client.post(f"{API}/quests/{q['id']}/start", headers=h)                   # starting from the library puts it on today
    assert r.status_code == 200 and q["id"] in seen(today())


def test_what_the_player_adds_for_today_always_has_a_place(client, db_factory):
    h = start(client, capacity=BARE["capacity"] | {"weekday_minutes": 10, "weekend_minutes": 10}, priorities=LIGHT | {"work": "focus"})
    act_one_done(db_factory)
    today = local_date("Asia/Kolkata").isoformat()
    ids = [make_quest(client, h, title=f"T{i}", attribute="body", estimated_minutes=40, minimum_minutes=10, scheduled_date=today)["id"] for i in range(3)]
    plan = client.post(f"{API}/checkin", json={"energy": "low"}, headers=h).json()
    mine = {i["quest"]["id"]: i["minutes"] for i in plan["items"] if i["quest"]["id"] in ids}
    assert mine == {i: 10 for i in ids}                                           # smaller on a low-energy day, never dropped
    plan = client.post(f"{API}/checkin", json={"energy": "medium"}, headers=h).json()
    assert {i["quest"]["id"]: i["minutes"] for i in plan["items"] if i["quest"]["id"] in ids} == {i: 40 for i in ids}


# ---------------------------------------------------------------- what completing gives back

def test_completion_returns_the_touch_one_quiet_line_a_day_and_a_kept_moment(client, db_factory):
    h = start(client)
    a = make_quest(client, h, title="Walk with mum", attribute="body", skill_id=skill_id(client, h, "body", "Endurance"), touches="relationships")
    r = finish(client, h, a["id"], reflection="She laughed the whole way.")
    assert r["touched"] == "relationships" and r["whisper"] and r["safety"] == {"help_card": False}
    b = make_quest(client, h, title="Again", attribute="body", skill_id=skill_id(client, h, "body", "Endurance"))
    assert finish(client, h, b["id"])["whisper"] is None                          # one a day
    week = get(client, h, f"/reviews/week/{local_date('Asia/Kolkata')}")
    assert week["kept"]["note"] == "She laughed the whole way."
    assert next(x for x in week["lanes"] if x["attribute"] == "relationships")["touches"] == 1
    assert client.post(f"{API}/moments/{week['kept']['id']}/hide", headers=h).status_code == 204
    assert get(client, h, f"/reviews/week/{local_date('Asia/Kolkata')}")["kept"] is None
    bad = client.post(f"{API}/quests", json={"title": "x", "attribute": "body", "touches": "body", "estimated_minutes": 5}, headers=h)
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "invalid_touch"


def test_private_and_sensitive_work_and_hard_words_get_no_line(client, db_factory):
    h = start(client)
    well = make_quest(client, h, attribute="mind", skill_id=skill_id(client, h, "mind", "Mental Well-being"))
    assert finish(client, h, well["id"], reflection="ok")["whisper"] is None
    q = make_quest(client, h, attribute="body", skill_id=skill_id(client, h, "body", "Strength"))
    r = finish(client, h, q["id"], reflection="I don't want to be alive")
    assert r["safety"]["help_card"] is True and r["whisper"] is None
    with db_factory() as db:
        assert db.scalar(select(func.count()).select_from(m.CharacterMoment)) == 0
        assert not [e for e in db.scalars(select(m.Event)) if "help" in str(e.payload) or "safety" in e.type]
        assert not [d for d in db.scalars(select(m.PlanningDecision)) if "help" in (d.title + str(d.change)).lower()]


def test_a_title_arrives_with_a_new_main_quest_and_nothing_locked_is_listed(client, db_factory):
    h = start(client)
    act_one_done(db_factory)
    assert client.post(f"{API}/goals", json={"title": "Too soon", "attribute": "work"}, headers=h).json()["new_title"] is None
    for i in range(3):
        finish(client, h, make_quest(client, h, title=f"L{i}", attribute="learning", skill_id=skill_id(client, h, "learning", "Knowledge"))["id"])
    r = client.post(f"{API}/goals", json={"title": "Learn Kannada", "attribute": "learning"}, headers=h).json()
    assert r["new_title"]["title"] == "Open Book"
    assert client.post(f"{API}/goals", json={"title": "Another", "attribute": "learning"}, headers=h).json()["new_title"] is None
    have = get(client, h, "/achievements")
    assert {a["code"] for a in have} >= {"open_book", "first_quest"} and all(a["unlocked_at"] for a in have)
    client.patch(f"{API}/me", json={"title": "Open Book"}, headers=h)
    finish(client, h, make_quest(client, h, title="More", attribute="body")["id"])
    assert get(client, h)["player"]["title"] == "Open Book"                       # a chosen title stays


# ---------------------------------------------------------------- the way back

def _drifting(client, db_factory):
    h = start(client, priorities=LIGHT | {"work": "focus", "learning": "grow"})
    act_one_done(db_factory)
    g = client.post(f"{API}/goals", json={"title": "Ship the portfolio", "attribute": "work", "milestones": ["Write the case study", "Publish"]}, headers=h).json()
    days_later(db_factory, 8)
    for i in range(3):
        finish(client, h, make_quest(client, h, title="Read a chapter", attribute="learning")["id"])
    client.post(f"{API}/plan/today/generate", headers=h)
    return h, g


def _shaped(client, h):
    return next((i["quest"] for i in get(client, h)["today"]["items"] if i["quest"]["shaped"]), None)


def test_the_way_back_starts_small_grows_after_a_yes_and_shrinks_after_not_today(client, db_factory):
    h, _ = _drifting(client, db_factory)
    q = _shaped(client, h)
    assert next(i["minutes"] for i in get(client, h)["today"]["items"] if i["quest"]["id"] == q["id"]) == 2
    assert q["title"] == "Open “Write the case study”" and q["estimated_minutes"] == 2 and q["shaped"]["after"] == "Read a chapter"
    assert "You set Work & Contribution to Strong" in q["shaped"]["why"]
    finish(client, h, q["id"], actual_minutes=2)
    assert _shaped(client, h)["status"] == "done"                                 # one a day; the next step waits for tomorrow
    days_later(db_factory)
    q = _shaped(client, h)
    assert q["estimated_minutes"] == 10
    xp = get(client, h)["player"]["xp"]["total"]
    assert client.post(f"{API}/quests/{q['id']}/not-today", headers=h).json() == {"question": False}
    assert _shaped(client, h) is None and get(client, h)["player"]["xp"]["total"] == xp
    assert all(x["attribute"] != "work" for x in get(client, h)["today"]["week"])      # the full-size one doesn't take its place
    client.post(f"{API}/plan/today/generate", headers=h)
    assert _shaped(client, h) is None
    asked = []
    for _ in range(3):
        days_later(db_factory)
        q = _shaped(client, h)
        assert q["estimated_minutes"] == 2
        asked.append(client.post(f"{API}/quests/{q['id']}/not-today", headers=h).json()["question"])
    assert asked == [False, False, True]
    assert get(client, h)["spotlight_question"] == {"lane": "work", "enjoying": "learning"}
    assert client.post(f"{API}/spotlight", json={"choice": "both"}, headers=h).status_code == 204
    s = {a["attribute"]: a["strength"] for a in get(client, h)["radar"]}
    assert s["work"] == s["learning"] == "Strong" and get(client, h)["spotlight_question"] is None


def test_the_way_back_can_be_turned_off_and_never_runs_on_a_break(client, db_factory):
    h, _ = _drifting(client, db_factory)
    assert _shaped(client, h)
    client.put(f"{API}/break", json={"days": 7}, headers=h)
    assert _shaped(client, h) is None and get(client, h)["spotlight_question"] is None
    client.delete(f"{API}/break", headers=h)
    assert _shaped(client, h)
    client.patch(f"{API}/me", json={"shape_quests": False}, headers=h)
    client.post(f"{API}/plan/today/generate", headers=h)
    assert _shaped(client, h) is None
    with db_factory() as db:
        assert db.scalar(select(m.ReturnPath.status)) == "off"


# ---------------------------------------------------------------- the path

def test_the_path_gives_ranges_three_paces_and_a_next_step(client, db_factory):
    h = start(client, priorities=LIGHT | {"work": "focus"})
    act_one_done(db_factory)
    g = client.post(f"{API}/goals", json={"title": "Interview-ready", "attribute": "work", "milestones": ["Basics", "Practice", "Mock"], "milestone_minutes": [120, 300, None]}, headers=h).json()
    assert g["on_path"]                                                            # the first active goal
    p = get(client, h, f"/goals/{g['id']}/path")
    assert p["first_guess"] and p["range"]["from"] < p["range"]["to"] and p == get(client, h, f"/goals/{g['id']}/path")      # steady through the day
    ends = {x["key"]: x["range"]["to"] for x in p["paces"]}
    assert ends["more"] <= ends["yours"] <= ends["lighter"] and p["milestones"][-1]["range"] == p["range"]
    assert p["next_step"] == {"quest_id": None, "title": "Begin: Basics", "minutes": 10, "milestone_id": p["milestones"][0]["id"]}
    assert get(client, h)["path"]["title"] == "Interview-ready"
    p = client.put(f"{API}/goals/{g['id']}/path", json={"pace": "more"}, headers=h).json()
    assert p["pace"] == "more" and p["range"] == next(x["range"] for x in p["paces"] if x["key"] == "more")
    p = client.put(f"{API}/goals/{g['id']}/path", json={"has_finish": False}, headers=h).json()
    assert p["range"] is None and all(x["range"] is None for x in p["milestones"])
    b = client.post(f"{API}/goals", json={"title": "Run 10K", "attribute": "body", "milestones": ["5K"]}, headers=h).json()
    assert not b["on_path"] and get(client, h, f"/goals/{b['id']}/path")["range"] is None
    client.put(f"{API}/goals/{b['id']}/path", json={"on_path": True}, headers=h)
    assert [x["on_path"] for x in get(client, h, "/goals") if x["id"] == g["id"]] == [False]
    client.post(f"{API}/goals/{b['id']}/status", json={"status": "completed"}, headers=h)
    assert get(client, h)["path"]["title"] == "Interview-ready"                    # and the next one takes over


# ---------------------------------------------------------------- weekly check, North Star, words

def test_the_weekly_check_offers_and_never_changes_a_strength(client, db_factory):
    h = start(client)
    act_one_done(db_factory)
    days_later(db_factory, 15)
    for i in range(4):
        finish(client, h, make_quest(client, h, title=f"R{i}", attribute="relationships")["id"])
    days_later(db_factory, 7)
    offers = get(client, h)["lane_suggestions"]
    assert [(o["attribute"], o["from_strength"], o["to_strength"]) for o in offers] == [("relationships", "Light", "Steady")]
    assert next(a for a in get(client, h)["radar"] if a["attribute"] == "relationships")["strength"] == "Light"
    client.post(f"{API}/lanes/suggestions/{offers[0]['id']}/dismiss", headers=h)
    days_later(db_factory, 7)
    assert get(client, h)["lane_suggestions"] == []


def test_north_star_drafts_come_after_three_clears_and_can_wait(client, db_factory):
    h = start(client)
    assert get(client, h)["north_star_drafts"] == []
    for i in range(3):
        finish(client, h, make_quest(client, h, title=f"B{i}", attribute="body")["id"])
    d = get(client, h)["north_star_drafts"]
    assert len(d) == 3 and "present for the people" in d[0]
    client.post(f"{API}/north-star/later", headers=h)
    assert get(client, h)["north_star_drafts"] == []
    assert client.put(f"{API}/north-star", json={"statement": "Be there for my people."}, headers=h).json()["statement"] == "Be there for my people."
    assert get(client, h)["north_star"]["values"] == []
    client.put(f"{API}/north-star", json={"statement": ""}, headers=h)
    assert get(client, h)["north_star"] is None


@pytest.mark.parametrize("busy", [True, False])
def test_nothing_the_player_reads_says_what_went_undone(client, db_factory, busy):
    """The whole of Status, the lanes, the week, the log and insights, after two hard weeks."""
    h = setup_player(client)
    onboard(client, h)
    act_one_done(db_factory)
    for day in range(16):
        s = get(client, h)
        if busy and day < 4:
            for i in s["today"]["items"][:1]:
                finish(client, h, i["quest"]["id"], outcome="not_cleared", blockers=["low_energy"], feel="too_hard")
        days_later(db_factory)
    text = " ".join(str(get(client, h, p)) for p in ("/status", "/attributes", f"/reviews/week/{local_date('Asia/Kolkata')}", "/insights", "/system-log", "/achievements")).lower()
    for fine in ("'not_cleared'", "leave the phone behind"):     # a neutral tally key, and a walk without a phone
        text = text.replace(fine, "")
    for word in BLAME:
        assert word not in text, (word, text[max(0, text.index(word) - 120):text.index(word) + 60])


def test_uat_tools_are_not_there_unless_asked_for(client):
    h = start(client)
    assert client.post(f"{API}/uat/skip-ahead", headers=h).status_code in (404, 405)
    assert "uat" not in client.get(f"{API}/health").json()


def test_a_testing_copy_tells_crawlers_to_stay_away(client, monkeypatch):
    from fastapi.testclient import TestClient
    from app.core.config import get_settings
    from app.main import create_app
    monkeypatch.setattr(get_settings(), "uat_tools", True)
    c = TestClient(create_app())
    r = c.get("/robots.txt")
    assert r.status_code == 200 and "Disallow: /" in r.text
    assert "noindex" in c.get("/api/v1/health").headers["x-robots-tag"]
    assert "x-robots-tag" not in client.get("/api/v1/health").headers
