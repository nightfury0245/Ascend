import json
import uuid

import httpx

from app.ai import gateway
from app.core.config import Settings


class _Db:
    def __init__(self):
        self.rows = []

    def add(self, row):
        self.rows.append(row)


def test_goal_proposal_respects_the_configured_output_cap(monkeypatch):
    seen = {}

    def post(url, **kwargs):
        seen.update(kwargs["json"])
        body = {
            "choices": [{"message": {"content": json.dumps({
                "title": "Run a half marathon", "attribute": "health", "skill_key": "endurance",
            })}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2},
        }
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(gateway.httpx, "post", post)
    db = _Db()
    result = gateway.propose_goal(
        db,
        Settings(ai_enabled=True, ai_base_url="http://strata.local/v1", ai_model="strata", ai_max_tokens=256),
        uuid.uuid4(),
        "Run a half marathon",
    )

    assert result["source"] == "ai"
    assert seen["max_tokens"] == 256
    assert db.rows[0].tokens_out == 2
