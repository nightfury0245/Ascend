import json
from datetime import timedelta
from uuid import UUID

import httpx
import pytest
from sqlalchemy import select

from app.core.config import Settings, get_settings
from app.db import models as m
from app.main import app
from .conftest import onboard, setup_player

API = "/api/v1/quest-builder"
ANSWERS = [{"q": "Where are you in your career?", "a": "Early career (0–2 yrs)"}, {"q": "What do you want next?", "a": "Land a job"}]
PERSONA = "You are an early-career analyst chasing your first data job and SQL joins trip you up."
BATTLE = {"title": "Join the fight", "persona": PERSONA, "why": "Joins are your stated gap.", "boss": "The Cartesian Golem",
          "questions": [{"prompt": f"Which join keeps unmatched rows, case {i}?", "options": ["INNER", "LEFT", "CROSS", "SELF"],
                         "correct_index": 1, "explanation": "LEFT JOIN keeps every row from the left table."} for i in range(5)]}
MISSION = {"title": "Rewrite one CV bullet with a number", "persona": PERSONA, "why": "Recruiters scan for results.",
           "description": "Open your CV, pick the weakest bullet and rewrite it as action plus result.", "minutes": 15,
           "criteria": ["One bullet rewritten", "It names a result"]}


@pytest.fixture(autouse=True)
def _clear(monkeypatch):
    monkeypatch.setattr("random.shuffle", lambda x: None)  # keep the fixture's answer positions
    yield
    app.dependency_overrides.clear()


def strata(monkeypatch, *replies):
    """Fake Strata: returns the given JSON replies in order (the last one repeats); records requests."""
    s = Settings(ai_enabled=True, ai_base_url="http://ai.local/v1", ai_model="test-model", ai_timeout_seconds=1, ai_max_tokens=256,
                 allow_registration=True)  # lets the ownership test sign up a second player
    app.dependency_overrides[get_settings] = lambda: s
    seen, queue = [], list(replies)

    def post(url, **kw):
        seen.append(kw["json"])
        body = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(body, Exception):
            raise body
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(body)}}],
                                         "usage": {"completion_tokens": 500}}, request=httpx.Request("POST", url))
    monkeypatch.setattr(httpx, "post", post)
    return seen


def ready(client):
    h = setup_player(client); onboard(client, h)
    return h


def build(client, h, style="battle", answers=ANSWERS, lane="career"):
    return client.post(API + "/builds", headers=h, json={"lane": lane, "style": style, "answers": answers})


def test_intro_lists_five_lanes_four_styles_and_two_fixed_questions_each(client, monkeypatch):
    h = ready(client); strata(monkeypatch, {})
    r = client.get(API, headers=h).json()
    assert r["lanes"] == ["career", "money", "relationships", "workout", "health"]
    assert [s["key"] for s in r["styles"]] == ["mission", "battle", "match", "flashcards"]
    assert all(len(r["fixed"][lane]) == 2 for lane in r["lanes"]) and r["ai_enabled"]


def test_followups_come_from_strata_and_stop_when_unusable_or_full(client, monkeypatch):
    h = ready(client)
    seen = strata(monkeypatch, {"question": "Which tool do you use most?", "options": ["SQL", "Excel", "Python", "Power BI"]})
    r = client.post(API + "/next-question", headers=h, json={"lane": "career", "style": "battle", "answers": ANSWERS}).json()
    assert r == {"done": False, "question": "Which tool do you use most?", "options": ["SQL", "Excel", "Python", "Power BI"]}
    assert seen[0]["reasoning_budget_tokens"] <= 192 and "Land a job" in seen[0]["messages"][1]["content"]
    strata(monkeypatch, {"question": "Where are you in your career?", "options": ["A", "B", "C"]})  # a repeat is not a follow-up
    assert client.post(API + "/next-question", headers=h, json={"lane": "career", "style": "battle", "answers": ANSWERS}).json() == {"done": True}
    full = ANSWERS + [{"q": f"Q{i}", "a": "x"} for i in range(3)]
    assert client.post(API + "/next-question", headers=h, json={"lane": "career", "style": "battle", "answers": full}).json() == {"done": True}


def test_battle_builds_in_background_hides_keys_grades_once_and_shares_the_daily_cap(client, db_factory, monkeypatch):
    h = ready(client); seen = strata(monkeypatch, BATTLE)
    r = build(client, h)
    assert r.status_code == 202, r.text
    assert r.json()["status"] == "building" and r.json()["eta_seconds"] > 0
    bid = r.json()["id"]
    got = client.get(f"{API}/builds/{bid}", headers=h).json()  # TestClient ran the background build
    assert got["status"] == "ready" and got["quest"]["boss"] == "The Cartesian Golem" and got["quest"]["persona"] == PERSONA
    assert "correct_index" not in json.dumps(got["quest"]) and "explanation" not in json.dumps(got["quest"])
    assert seen[0]["reasoning_budget_tokens"] >= 1024 and "Land a job" in seen[0]["messages"][1]["content"]
    assert "correct_index" not in json.dumps(client.get("/api/v1/me/export", headers=h).json()["quest_builds"])
    assert [b["id"] for b in client.get(API, headers=h).json()["builds"]] == [bid]
    with db_factory() as db:  # Daily five already paid 6 today
        p = db.scalar(select(m.Player))
        from app.core.timeutil import local_date, utcnow
        day = local_date(p.timezone)
        db.add(m.XpLedger(player_id=p.id, idempotency_key=f"practice:{day.isoformat()}", amount=6, attribute="career",
                          reason="Daily five", breakdown=[], occurred_at=utcnow(), local_date=day))
        db.commit()
    assert client.post(f"{API}/builds/{bid}/answers", headers=h, json={"question_index": 1, "selected_index": 1}).status_code == 409
    for i in range(5):
        res = client.post(f"{API}/builds/{bid}/answers", headers=h, json={"question_index": i, "selected_index": 1 if i else 0})
        assert res.status_code == 200, res.text
    done = res.json()
    assert done["completed"] and done["correct"] == 4 and done["xp_awarded"] == 4  # 8 earned, 4 left under the 10 cap
    assert done["plays"][0]["correct_index"] == 1 and not done["plays"][0]["correct"]
    again = client.post(f"{API}/builds/{bid}/answers", headers=h, json={"question_index": 4, "selected_index": 1})
    assert again.status_code == 200 and again.json()["xp_awarded"] == 4
    assert client.get(API, headers=h).json()["builds"] == []  # a finished battle is no longer "ready"
    with db_factory() as db:
        assert db.scalar(select(m.XpLedger.amount).where(m.XpLedger.idempotency_key.like("battle:%"))) == 4
        assert db.query(m.Evidence).count() == 0


def test_mission_becomes_a_real_quest_for_today_and_feedback_reaches_the_next_build(client, db_factory, monkeypatch):
    h = ready(client); strata(monkeypatch, MISSION)
    bid = build(client, h, "mission").json()["id"]
    got = client.get(f"{API}/builds/{bid}", headers=h).json()
    assert got["status"] == "ready" and got["quest"]["minutes"] == 15
    acc = client.post(f"{API}/builds/{bid}/accept", headers=h)
    assert acc.status_code == 200, acc.text
    q = acc.json()["quest"]
    assert q["title"] == MISSION["title"] and q["attribute"] == "career" and q["source"] == "ai"
    assert client.post(f"{API}/builds/{bid}/accept", headers=h).json()["quest"]["id"] == q["id"]  # idempotent
    assert client.post(f"{API}/builds/{bid}/feedback", headers=h, json={"value": "too_easy"}).json()["feedback"] == "too_easy"
    seen = strata(monkeypatch, MISSION)
    assert build(client, h, "mission").json()["eta_seconds"] == 5  # ETA now follows the last real (instant, faked) build
    assert '"their_last_quest_in_this_lane_was": "too easy"' in seen[0]["messages"][1]["content"]
    assert client.get(API, headers=h).json()["saved_answers"]["career"] == ANSWERS


def test_accepted_mission_stays_in_today_even_in_a_dormant_lane_and_is_not_lost_overnight(client, db_factory, monkeypatch):
    h = ready(client); strata(monkeypatch, MISSION)  # onboard() makes Money dormant
    client.get("/api/v1/plan/today", headers=h)
    qid = client.post(f"{API}/builds/{build(client, h, 'mission', lane='money').json()['id']}/accept", headers=h).json()["quest"]["id"]
    today = lambda r: [i["quest"]["id"] for i in r.json()["items"]].count(qid)
    assert today(client.get("/api/v1/plan/today", headers=h)) == 1
    assert today(client.post("/api/v1/plan/today/generate", headers=h)) == 1  # survives a replan
    with db_factory() as db:
        from app.services import planning
        from app.core.timeutil import utcnow
        planning.ensure_rollover(db, db.scalar(select(m.Player)), utcnow() + timedelta(days=1))
        q = db.get(m.Quest, UUID(qid))
        assert q.status == "planned" and q.scheduled_date is None  # back in the pool, not expired


def test_opening_the_builder_wakes_an_idle_strata_once(client, monkeypatch):
    from app.services import quest_builder as svc
    h = ready(client); seen = strata(monkeypatch, {})
    monkeypatch.setattr(svc, "_last_ask", float("-inf"))
    client.get(API, headers=h); client.get(API, headers=h)
    assert len(seen) == 1 and seen[0]["max_tokens"] == 1


def test_rejected_or_dropped_replies_retry_once_then_fail_honestly(client, monkeypatch):
    h = ready(client)
    seen = strata(monkeypatch, {"title": "x"}, httpx.RemoteProtocolError("dropped"))
    bid = build(client, h).json()["id"]
    got = client.get(f"{API}/builds/{bid}", headers=h).json()
    assert len(seen) == 2 and got["status"] == "failed" and "Try again" in got["error"] and "quest" not in got
    strata(monkeypatch, BATTLE)
    assert client.get(f"{API}/builds/{bid}", headers=h).json()["status"] == "failed"
    assert build(client, h).json()["id"] != bid  # a new try is a new build


def test_guards_ai_off_too_few_answers_one_build_at_a_time_and_ownership(client, db_factory, monkeypatch):
    h = ready(client)
    app.dependency_overrides[get_settings] = lambda: Settings(ai_enabled=False)
    assert build(client, h).status_code == 409
    strata(monkeypatch, BATTLE)
    assert build(client, h, answers=ANSWERS[:1]).status_code == 400
    assert client.post(API + "/builds", headers=h, json={"lane": "career", "style": "boss", "answers": ANSWERS}).status_code == 422
    with db_factory() as db:  # a build already in flight is returned instead of starting a second
        p = db.scalar(select(m.Player))
        row = m.QuestBuild(player_id=p.id, lane="career", style="battle", answers=ANSWERS, eta_seconds=40, status="building")
        db.add(row); db.commit(); busy = str(row.id)
    assert build(client, h).json()["id"] == busy
    other = setup_player(client, email="other@example.com"); onboard(client, other)
    assert client.get(f"{API}/builds/{busy}", headers=other).status_code == 404
    assert client.post(f"{API}/builds/{busy}/dismiss", headers=h).json()["status"] == "dismissed"
