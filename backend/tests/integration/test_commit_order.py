"""Writes must be committed before the client sees a success response.

FastAPI runs the exit code of `yield` dependencies after the response by default; if the session committed
there, a client could read its own write too early (seen in e2e: onboarding said 201, the next /me said
"not onboarded"). get_db therefore uses scope="function".
"""
import asyncio
import json

from app.db import session as dbs
from app.main import create_app


def test_commit_happens_before_response_starts(db_factory):
    events: list[str] = []
    real = dbs._factory

    def recording_factory():
        s = real()
        orig = s.commit

        def commit():
            events.append("commit")
            return orig()
        s.commit = commit
        return s

    dbs.set_session_factory(recording_factory)
    try:
        app = create_app()
        body = json.dumps({"email": "order@example.com", "password": "correct horse battery", "display_name": "O"}).encode()
        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
                 "path": "/api/v1/auth/setup", "raw_path": b"/api/v1/auth/setup", "query_string": b"", "root_path": "",
                 "headers": [(b"content-type", b"application/json"), (b"host", b"testserver")],
                 "client": ("127.0.0.1", 1), "server": ("testserver", 80)}
        sent = False

        async def receive():
            nonlocal sent
            if sent:
                await asyncio.sleep(3600)
            sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        status = {}

        async def send(msg):
            if msg["type"] == "http.response.start":
                events.append("response")
                status["code"] = msg["status"]

        asyncio.run(app(scope, receive, send))
        assert status["code"] == 201
        assert "commit" in events and events.index("commit") < events.index("response"), events
    finally:
        dbs.set_session_factory(real)
