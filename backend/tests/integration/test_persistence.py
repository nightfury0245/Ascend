import os
import uuid
from datetime import date, datetime, timezone

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.exc import IntegrityError

from app.db import models as m
from app.db.session import session_factory, set_session_factory

from .conftest import URL, finish, make_quest, onboard, setup_player

API = "/api/v1"


def test_migrations_round_trip(engine):
    url = URL.rsplit("/", 1)[0] + "/player_migrations"
    admin = create_engine(URL.rsplit("/", 1)[0] + "/postgres", isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text("DROP DATABASE IF EXISTS player_migrations"))
        c.execute(text("CREATE DATABASE player_migrations"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "..", "app", "db", "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "0001")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    with pytest.raises(NotImplementedError):         # Core Lanes V1 (0002) is one-way: restore a backup instead
        command.downgrade(cfg, "0001")
    eng = create_engine(url)
    with eng.connect() as c:
        tables = set(c.execute(text("select tablename from pg_tables where schemaname='public'")).scalars())
    eng.dispose()
    assert {"players", "quests", "xp_ledger", "evidence", "events"} <= tables
    with admin.connect() as c:
        c.execute(text("DROP DATABASE player_migrations"))
    admin.dispose()


def _player(db):
    p = m.Player(email=f"{uuid.uuid4()}@x.com", password_hash="x", display_name="P", timezone="UTC")
    db.add(p)
    db.flush()
    return p


def test_ledger_unique_key_enforced_by_database(db_factory):
    with db_factory() as db:
        p = _player(db)
        now = datetime.now(timezone.utc)
        db.add(m.XpLedger(player_id=p.id, idempotency_key="quest:1:completion", amount=10, reason="a", occurred_at=now, local_date=date.today()))
        db.flush()
        db.add(m.XpLedger(player_id=p.id, idempotency_key="quest:1:completion", amount=10, reason="b", occurred_at=now, local_date=date.today()))
        with pytest.raises(IntegrityError):
            db.flush()


def test_check_constraints(db_factory):
    with db_factory() as db:
        p = _player(db)
        db.add(m.Quest(player_id=p.id, kind="daily", title="x", attribute="health", difficulty=9, estimated_minutes=10, minimum_minutes=5))
        with pytest.raises(IntegrityError):
            db.flush()
    with db_factory() as db:
        p = _player(db)
        db.add(m.Quest(player_id=p.id, kind="daily", title="x", attribute="health", difficulty=2, estimated_minutes=10, minimum_minutes=20))
        with pytest.raises(IntegrityError):
            db.flush()
    with db_factory() as db:
        p = _player(db)
        db.add(m.AttributeSetting(player_id=p.id, attribute="luck", priority="focus"))
        with pytest.raises(IntegrityError):
            db.flush()


def test_one_evidence_row_per_quest(db_factory):
    with db_factory() as db:
        p = _player(db)
        s = m.Skill(player_id=p.id, attribute="health", key="strength", name="Strength")
        q = m.Quest(player_id=p.id, kind="daily", title="x", attribute="health", difficulty=2, estimated_minutes=10, minimum_minutes=5)
        db.add_all([s, q])
        db.flush()
        now = datetime.now(timezone.utc)
        db.add(m.Evidence(player_id=p.id, skill_id=s.id, kind="quest", quest_id=q.id, occurred_at=now, local_date=date.today(), idempotency_key="a"))
        db.flush()
        db.add(m.Evidence(player_id=p.id, skill_id=s.id, kind="quest", quest_id=q.id, occurred_at=now, local_date=date.today(), idempotency_key="b"))
        with pytest.raises(IntegrityError):
            db.flush()


def test_data_survives_restart_and_account_deletion_cascades(client, engine):
    h = setup_player(client)
    onboard(client, h)
    q = make_quest(client, h)
    finish(client, h, q["id"])
    # "restart": new engine, new session factory, new app client
    from app.main import create_app
    fresh_engine = create_engine(URL, connect_args={"options": "-c timezone=UTC"})
    set_session_factory(session_factory(fresh_engine))
    with TestClient(create_app()) as c2:
        r = c2.post(f"{API}/auth/login", json={"email": "dheeraj@example.com", "password": "correct horse battery"})
        h2 = {"Authorization": f"Bearer {r.json()['access_token']}"}
        status = c2.get(f"{API}/status", headers=h2).json()
        assert status["player"]["xp"]["total"] > 0
        assert c2.get(f"{API}/quests?status=done", headers=h2).json()[0]["id"] == q["id"]
        export = c2.get(f"{API}/me/export", headers=h2).json()
        assert export["format"] == "player-system-export" and len(export["quests"]) >= 1
        assert "password_hash" not in export["player"]
        assert c2.request("DELETE", f"{API}/me", json={"password": "wrong password"}, headers=h2).status_code == 400
        assert c2.request("DELETE", f"{API}/me", json={"password": "correct horse battery"}, headers=h2).status_code == 204
    with engine.connect() as c:
        for table in ("players", "quests", "skills", "xp_ledger", "evidence", "events", "sessions"):
            assert c.execute(text(f"select count(*) from {table}")).scalar() == 0, table
    fresh_engine.dispose()
