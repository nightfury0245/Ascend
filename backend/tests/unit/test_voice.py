from xml.etree.ElementTree import fromstring

import pytest

from app.domain import voice


def test_neutral_test_twiml_has_no_recording_webhooks_or_private_context():
    root = fromstring(voice.twiml(voice.SCRIPT))
    assert [e.tag for e in root] == ["Say", "Hangup"]
    assert "AI assistant" in root.find("Say").text
    assert "http" not in voice.twiml(voice.SCRIPT)
    assert fromstring(voice.twiml("A < B & C")).find("Say").text == "A < B & C"


@pytest.mark.parametrize("number,valid", [("+15551234567", True), ("+918888888888", True),
    ("8888888888", False), ("+0123456789", False), ("+91;call", False)])
def test_destination_is_strict_e164(number, valid):
    assert voice.valid_number(number) is valid


def test_live_gate_requires_each_explicit_pilot_condition():
    context = dict(enabled=True, consent=True, operator=True, target_valid=True, linked=True, verified=True,
                   provider_ready=True, active=False, calls_today=0, hour=12)
    assert voice.live_reason(**context) is None
    for k in ("enabled", "consent", "operator", "target_valid", "linked", "verified", "provider_ready"):
        assert voice.live_reason(**(context | {k: False})) is not None
    assert voice.live_reason(**(context | {"active": True})) == "call_already_active"
    assert voice.live_reason(**(context | {"calls_today": 1})) == "daily_test_limit"
    for hour in (0, 8, 21, 23):
        assert voice.live_reason(**(context | {"hour": hour})) == "quiet_hours"
