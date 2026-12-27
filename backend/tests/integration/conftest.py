"""Integration tests run against a real PostgreSQL database.

Set TEST_DATABASE_URL (default: postgresql+psycopg://postgres@localhost:5433/player_test).
The schema is rebuilt with Alembic once per session and truncated before every test.
"""
from __future__ import annotations

import os

os.environ.setdefault("TEST_DATABASE_URL", "postgresql+psycopg://postgres@localhost:5433/player_test")
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
os.environ["ENVIRONMENT"] = "test"
os.environ["COOKIE_SECURE"] = "false"
os.environ["ALLOW_REGISTRATION"] = "false"  # test the closed default independently of OLE's signup-retest flag

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from app.api.v1.auth import limiter
from app.db.models import Base
from app.db.session import session_factory, set_session_factory

URL = os.environ["TEST_DATABASE_URL"]


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(URL, future=True, connect_args={"options": "-c timezone=UTC"})
    try:
        with eng.connect() as c:
            c.execute(text("select 1"))
    except OperationalError:
        pytest.skip("PostgreSQL test database not reachable; set TEST_DATABASE_URL")
    with eng.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "..", "app", "db", "migrations"))
    cfg.set_main_option("sqlalchemy.url", URL)
    command.upgrade(cfg, "head")
    yield eng
    eng.dispose()


@pytest.fixture
def db_factory(engine):
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as c:
        c.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    factory = session_factory(engine)
    set_session_factory(factory)
    limiter.reset()
    return factory


@pytest.fixture
def client(db_factory):
    from app.main import app
    with TestClient(app) as c:
        yield c


PASSWORD = "correct horse battery"


@pytest.fixture
def planning_morning(monkeypatch):
    from datetime import datetime, time, timezone
    from app.api.v1 import game
    from app.core.timeutil import local_date
    from app.services import planning, scans
    morning = datetime.combine(local_date("Asia/Kolkata"), time(3, 30), tzinfo=timezone.utc)
    for module in (game, planning, scans):
        monkeypatch.setattr(module, "utcnow", lambda: morning)


def setup_player(client: TestClient, email="dheeraj@example.com", tz="Asia/Kolkata") -> dict:
    r = client.post("/api/v1/auth/setup", json={"email": email, "password": PASSWORD, "display_name": "Dheeraj",
                                                "timezone": tz})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


ONBOARDING = {
    "display_name": "Dheeraj", "timezone": "Asia/Kolkata",
    "north_star": {"statement": "Build a life of craft, freedom and the people I love.", "values": ["Craft", "Freedom", "Family"],
                   "aspiration": "Senior engineer, financially free, close to family"},
    "priorities": {"money": "dormant", "work": "focus", "relationships": "maintain", "body": "grow", "mind": "grow", "learning": "maintain"},
    "capacity": {"weekday_minutes": 110, "weekend_minutes": 180, "wake_time": "07:00", "sleep_time": "23:30",
                 "preferred_window": "evening"},
    "protected_blocks": [
        {"label": "Sleep", "category": "sleep", "start_time": "23:30", "end_time": "07:00"},
        {"label": "Work", "category": "work", "start_time": "10:00", "end_time": "19:00", "days_of_week": [0, 1, 2, 3, 4]},
        {"label": "Gym", "category": "exercise", "start_time": "19:30", "end_time": "20:30"},
        {"label": "Dinner", "category": "relationship", "start_time": "20:45", "end_time": "21:30"},
    ],
    "development_areas": [{"attribute": "work", "skill_key": "earning_power", "claimed_state": 2},
                          {"attribute": "body", "skill_key": "endurance", "claimed_state": 3},
                          {"attribute": "relationships", "skill_key": "family"},
                          {"attribute": "work", "skill_key": "communication"}],
    "goals": [{"title": "Become interview-ready for backend roles", "attribute": "work", "skill_key": "earning_power",
               "priority": "critical", "serves_value": "Freedom", "target_date": "2027-03-31",
               "milestones": ["Foundations", "Pattern mastery"], "specialisations": ["Graphs", "Dynamic Programming"]}],
}


def onboard(client: TestClient, headers: dict, **overrides) -> None:
    body = {**ONBOARDING, **overrides}
    r = client.post("/api/v1/onboarding/complete", json=body, headers=headers)
    assert r.status_code == 201, r.text


def skill_id(client: TestClient, headers: dict, attribute: str, name: str) -> str:
    tree = client.get(f"/api/v1/attributes/{attribute}", headers=headers).json()["skills"]
    for s in tree:
        if s["name"] == name:
            return s["id"]
        for c in s["children"]:
            if c["name"] == name:
                return c["id"]
    raise AssertionError(f"skill {name} not found")


def make_quest(client: TestClient, headers: dict, **kw) -> dict:
    body = {"kind": "daily", "title": "Graph Gate", "attribute": "work", "estimated_minutes": 60, "minimum_minutes": 30,
            "difficulty": 3, **kw}
    r = client.post("/api/v1/quests", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def finish(client: TestClient, headers: dict, quest_id: str, **kw) -> dict:
    body = {"outcome": "cleared", "actual_minutes": 50, "feel": "right", "engagement": 4,
            "feel_explicit": True, "engagement_explicit": True, **kw}
    r = client.post(f"/api/v1/quests/{quest_id}/complete", json=body, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()
