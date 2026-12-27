"""0013 → 0014 → 0015 and back, on real five-lane rows. Nothing is lost in either direction."""
import json
import uuid

import pytest
from alembic import command
from sqlalchemy import text

from app.api.v1.auth import limiter
from app.db.session import session_factory, set_session_factory

from .conftest import PASSWORD
from .test_core_lanes_migration import _cfg, _reset

API = "/api/v1"
TABLES = ("attribute_settings", "attribute_progress", "skills", "goals", "quests", "xp_ledger", "evidence", "planning_decisions",
          "practice_sessions", "scan_drafts", "milestones", "north_star", "achievements")


def _dump(engine) -> dict:
    with engine.connect() as c:
        return {t: sorted(json.dumps(r[0], sort_keys=True) for r in c.execute(text(f"SELECT to_jsonb(t) FROM {t} t"))) for t in TABLES}


def _seed_five(engine) -> dict:
    from argon2 import PasswordHasher
    ids = {k: uuid.uuid4() for k in ("p", "strength", "wellbeing", "knowledge", "critical", "earning", "graphs", "custom_w", "custom_h", "goal", "q_run", "q_calm", "q_read")}
    with engine.begin() as c:
        x = lambda sql, **kw: c.execute(text(sql), ids | kw)  # noqa: E731
        x("INSERT INTO players (id, email, password_hash, display_name, timezone, onboarding_completed_at, last_rollover_date, activation_stage) "
          "VALUES (:p, 'five@example.com', :h, 'Five', 'Asia/Kolkata', now() - interval '60 days', (now() AT TIME ZONE 'Asia/Kolkata')::date, 'activated')",
          h=PasswordHasher().hash(PASSWORD))
        for a, v in {"money": "maintain", "career": "focus", "relationships": "dormant", "workout": "grow", "health": "focus"}.items():
            x("INSERT INTO attribute_settings (player_id, attribute, priority) VALUES (:p, :a, :v)", a=a, v=v)
        for a, n in (("workout", 1000), ("health", 1000), ("career", 1000)):
            x("INSERT INTO attribute_progress (player_id, attribute, xp, level, development_score) VALUES (:p, :a, :n, 3, 12)", a=a, n=n)
        for k, a, key, name, custom, parent in (("strength", "workout", "strength", "Strength", False, None), ("wellbeing", "health", "mental_wellbeing", "Mental Well-being", False, None),
                                       ("knowledge", "career", "knowledge", "Knowledge", False, None), ("critical", "career", "critical_thinking", "Critical Thinking", False, None), ("earning", "career", "earning_power", "Earning Power", False, None),
                                       ("graphs", "career", "graphs", "Graphs", True, "earning"), ("custom_w", "workout", "breath", "Breath", True, None), ("custom_h", "health", "breath", "Breath", True, None)):
            x("INSERT INTO skills (id, player_id, attribute, key, name, is_custom, parent_id, awakened_at, verified_state, is_sensitive) VALUES (:i, :p, :a, :key, :n, :cu, :par, CASE WHEN :aw THEN now() END, 1, :s)",
              i=ids[k], a=a, key=key, n=name, aw=k != "critical", cu=custom, par=ids[parent] if parent else None, s=k == "wellbeing")
        x("INSERT INTO goals (id, player_id, title, attribute, skill_id, also_builds, status) VALUES (:goal, :p, 'Read more', 'career', :knowledge, '{workout,health,money}', 'active')")
        for q, a, s in (("q_run", "workout", "strength"), ("q_calm", "health", "wellbeing"), ("q_read", "career", "knowledge")):
            x("INSERT INTO quests (id, player_id, kind, title, attribute, skill_id, goal_id, difficulty, estimated_minutes, minimum_minutes, status, outcome) "
              "VALUES (:i, :p, 'daily', :t, :a, :s, :g, 2, 20, 10, 'done', 'cleared')", i=ids[q], t=q, a=a, s=ids[s], g=ids["goal"] if q == "q_read" else None)
            x("INSERT INTO xp_ledger (player_id, idempotency_key, amount, attribute, skill_id, quest_id, reason, occurred_at, local_date) "
              "VALUES (:p, :k, 1000, :a, :s, :i, 'x', now(), current_date - 1)", k=q, a=a, s=ids[s], i=ids[q])
            x("INSERT INTO evidence (id, player_id, skill_id, quest_id, kind, occurred_at, local_date, outcome, difficulty, idempotency_key) "
              "VALUES (gen_random_uuid(), :p, :s, :i, 'quest', now(), current_date - 1, 'cleared', 2, :k)", s=ids[s], i=ids[q], k="e" + q)
        for a in ("workout", "health", "career"):
            x("INSERT INTO progress_snapshots (player_id, local_date, attribute, development_score, xp, level) VALUES (:p, current_date - 3, :a, 10, 100, 2)", a=a)
        x("INSERT INTO scan_drafts (player_id, lane, revision, catalogue_version, data, status, proposal) VALUES (:p, 'career', 2, 'scan-v2', '{\"outcome\": \"interview\"}', 'draft', '{\"lane\": \"career\"}')")
        x("INSERT INTO capacity (player_id, weekday_minutes, weekend_minutes, wake_time, sleep_time, preferred_window) VALUES (:p, 60, 90, '07:00', '23:00', 'evening')")
        x("INSERT INTO north_star (player_id, statement, \"values\") VALUES (:p, 'Be there', '{Family}')")
    return ids


@pytest.fixture
def upgraded(engine):
    cfg = _cfg()
    _reset(engine, cfg, "0013")
    try:
        ids = _seed_five(engine)
        before = _dump(engine)
        command.upgrade(cfg, "head")
        engine.dispose()
        set_session_factory(session_factory(engine))
        limiter.reset()
        yield cfg, ids, before
    finally:
        engine.dispose()
        _reset(engine, cfg, "head")
        engine.dispose()


def _login(client):
    r = client.post(f"{API}/auth/login", json={"email": "five@example.com", "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _app():
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


def test_rows_map_merge_and_come_back_exactly(engine, upgraded):
    cfg, ids, before = upgraded
    with engine.connect() as c:
        q = lambda sql: c.execute(text(sql)).all()  # noqa: E731
        assert dict(q("SELECT attribute, priority FROM attribute_settings")) == {
            "body": "focus", "mind": "maintain", "money": "maintain", "relationships": "dormant", "work": "focus", "learning": "maintain"}
        keys = q("SELECT attribute, key FROM skills WHERE is_custom ORDER BY attribute, key")
        assert len(keys) == 3 and ("body", "breath") in keys and ("work", "graphs") in keys and len({k for a, k in keys if a == "body"}) == 2
        seeded = q("SELECT attribute, key FROM skills WHERE origin_attribute IS NULL")
        assert ("body", "sleep") in seeded and ("learning", "knowledge") not in seeded and ("mind", "mental_wellbeing") not in seeded   # never twice
        assert q("SELECT also_builds FROM goals")[0][0] == ["body", "money"]
        assert q("SELECT sum(amount) FROM xp_ledger WHERE attribute = 'body'")[0][0] == 2000
        assert sorted(x[0]["to"] for x in q("SELECT proposal FROM lane_suggestions")) == ["learning", "mind"]
        assert q("SELECT lane, proposal->>'lane' FROM scan_drafts") == [("work", "work")]
        assert q("SELECT on_path FROM goals")[0][0] is True
    command.downgrade(cfg, "0013")
    after = _dump(engine)
    for t in TABLES:
        assert after[t] == before[t], t


def test_the_app_after_the_upgrade_and_a_second_round_trip(engine, upgraded):
    cfg, ids, before = upgraded
    with _app() as client:
        h = _login(client)
        s = client.get(f"{API}/status", headers=h).json()
        assert "error" not in s, s
        up = s["lanes_upgrade"]
        assert up["show_explainer"] and {o["to"] for o in up["offers"]} == {"mind", "learning"}
        assert up["body_note"]["new_level"] >= max(up["body_note"]["old_levels"].values())
        assert s["player"]["xp"]["total"] == 3000                                  # the Player's level is untouched
        hist = client.get(f"{API}/progress/history", headers=h).json()["attributes"]
        assert hist["body"][0]["xp"] == 200 and hist["work"][0]["xp"] == 100      # old days read through the map
        assert client.post(f"{API}/lanes/upgrade/seen", headers=h).status_code == 204
        learn = next(o for o in up["offers"] if o["to"] == "learning")
        r = client.post(f"{API}/lanes/suggestions/{learn['id']}/accept", headers=h).json()
        assert r["to"] == "learning" and set(r["recomputed"]) == {"work", "learning"}
        assert client.post(f"{API}/lanes/suggestions/{learn['id']}/accept", headers=h).json() == {"status": "accepted"}     # a retry moves nothing
        mind = next(o for o in up["offers"] if o["to"] == "mind")
        assert client.post(f"{API}/lanes/suggestions/{mind['id']}/dismiss", headers=h).json() == {"status": "dismissed"}
        assert client.get(f"{API}/status", headers=h).json()["lanes_upgrade"] is None
    with engine.connect() as c:
        assert c.execute(text("SELECT attribute FROM quests WHERE title = 'q_read'")).scalar() == "learning"
    command.downgrade(cfg, "0013")
    with engine.connect() as c:                                                   # the five-lane app sees its own values again
        assert c.execute(text("SELECT attribute FROM quests WHERE title = 'q_read'")).scalar() == "career"
        assert dict(c.execute(text("SELECT attribute, priority FROM attribute_settings")).all())["health"] == "focus"
    command.upgrade(cfg, "head")
    with engine.connect() as c:                                                   # and the move made on six lanes is not forgotten
        assert c.execute(text("SELECT attribute FROM quests WHERE title = 'q_read'")).scalar() == "learning"
        assert c.execute(text("SELECT attribute FROM skills WHERE id = :i"), {"i": ids["knowledge"]}).scalar() == "learning"
