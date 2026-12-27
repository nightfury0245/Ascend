"""Core Lanes V1 migration (0001 → 0002) against real legacy rows."""
import os
import uuid

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from .conftest import URL

P = uuid.uuid4()


def _cfg() -> Config:
    here = os.path.dirname(__file__)
    cfg = Config(os.path.join(here, "..", "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(here, "..", "..", "app", "db", "migrations"))
    cfg.set_main_option("sqlalchemy.url", URL)
    return cfg


def _skill(c, attr, key, parent=None, custom=False):
    return c.execute(text("INSERT INTO skills (id, player_id, attribute, key, name, parent_id, is_custom, verified_state) "
                          "VALUES (gen_random_uuid(), :p, :a, :k, :k, :parent, :c, 3) RETURNING id"),
                     {"p": P, "a": attr, "k": key, "parent": parent, "c": custom}).scalar()


def _quest(c, title, attr, skill=None):
    c.execute(text("INSERT INTO quests (id, player_id, kind, title, attribute, skill_id, difficulty, estimated_minutes, minimum_minutes) "
                   "VALUES (gen_random_uuid(), :p, 'daily', :t, :a, :s, 2, 20, 10)"), {"p": P, "t": title, "a": attr, "s": skill})


def _reset(engine, cfg, revision):
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    command.upgrade(cfg, revision)


def test_legacy_data_maps_to_lanes_or_is_dropped(engine):
    cfg = _cfg()
    _reset(engine, cfg, "0001")
    try:
        _migrate_and_check(engine, cfg)
    finally:
        _reset(engine, cfg, "head")   # the other tests need a clean head schema even if this one fails


def _migrate_and_check(engine, cfg):
    with engine.begin() as c:
        c.execute(text("INSERT INTO players (id, email, password_hash, display_name, timezone, last_rollover_date) "
                       "VALUES (:p, 'm@example.com', 'x', 'M', 'Asia/Kolkata', '2026-11-10')"), {"p": P})
        for attr, prio in {"health": "focus", "wealth": "focus", "wisdom": "grow", "connection": "maintain",
                           "character": "grow", "contribution": "dormant"}.items():
            c.execute(text("INSERT INTO attribute_settings (player_id, attribute, priority) VALUES (:p, :a, :v)"),
                      {"p": P, "a": attr, "v": prio})
        strength = _skill(c, "health", "strength")
        earning = _skill(c, "wealth", "earning_power")
        graphs = _skill(c, "wealth", "graphs", parent=earning, custom=True)
        courage = _skill(c, "character", "courage")
        _skill(c, "wisdom", "knowledge")
        _skill(c, "contribution", "knowledge", custom=True)
        _skill(c, "wisdom", "creativity")
        c.execute(text("INSERT INTO evidence (id, player_id, skill_id, kind, occurred_at, local_date, idempotency_key) "
                       "VALUES (gen_random_uuid(), :p, :s, 'pattern', now(), '2026-11-09', 'pattern:courage')"), {"p": P, "s": courage})
        _quest(c, "Squats", "health", strength)
        _quest(c, "Graph Gate", "wealth", graphs)
        _quest(c, "Be brave", "character", courage)
        _quest(c, "Call mum", "connection")
        c.execute(text("INSERT INTO goals (id, player_id, title, attribute, also_builds) VALUES "
                       "(gen_random_uuid(), :p, 'Interview-ready', 'wealth', '{wisdom,character,wealth}'), "
                       "(gen_random_uuid(), :p, 'Patience', 'character', '{}')"),
                  {"p": P})
        for key, amount, attr, skill in [("a", 100, "health", strength), ("b", 50, "character", courage),
                                         ("c", 30, None, None), ("d", 20, "wisdom", None)]:
            c.execute(text("INSERT INTO xp_ledger (player_id, idempotency_key, amount, attribute, skill_id, reason, occurred_at, local_date) "
                           "VALUES (:p, :k, :n, :a, :s, 'x', now(), '2026-11-09')"), {"p": P, "k": key, "n": amount, "a": attr, "s": skill})
        for attr in ("wealth", "health"):
            c.execute(text("INSERT INTO progress_snapshots (player_id, local_date, attribute, development_score, xp, level) VALUES (:p, '2026-11-09', :a, 10, 10, 1)"), {"p": P, "a": attr})
        c.execute(text("INSERT INTO achievements (player_id, code, unlocked_at) VALUES (:p, 'unbroken', now()), (:p, 'first_quest', now())"), {"p": P})

    command.upgrade(cfg, "0002")          # the five lanes of its time; 0014 has its own test

    with engine.connect() as c:
        q = lambda sql: c.execute(text(sql)).all()  # noqa: E731
        assert dict(q("SELECT attribute, priority FROM attribute_settings")) == {
            "money": "focus", "career": "grow", "relationships": "maintain", "workout": "focus", "health": "grow"}
        assert sorted(q("SELECT attribute, key FROM skills")) == [
            ("career", "earning_power"), ("career", "graphs"), ("career", "knowledge"),
            ("career", "knowledge_contribution"), ("workout", "strength")]
        assert q("SELECT count(*) FROM evidence")[0][0] == 0
        assert sorted(q("SELECT title, attribute FROM quests")) == [
            ("Call mum", "relationships"), ("Graph Gate", "career"), ("Squats", "workout")]
        assert q("SELECT title, attribute, also_builds FROM goals") == [("Interview-ready", "money", ["career"])]
        assert sorted(q("SELECT idempotency_key, attribute FROM xp_ledger")) == [
            ("a", "workout"), ("b", None), ("c", None), ("d", "career")]
        assert q("SELECT attribute FROM progress_snapshots") == [("money",)]
        assert q("SELECT code FROM achievements") == [("first_quest",)]
        assert q("SELECT count(*) FROM attribute_progress")[0][0] == 0
        assert str(q("SELECT last_rollover_date FROM players")[0][0]) == "2026-11-09"
