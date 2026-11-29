"""First calling milestone: a short neutral connection check, not a conversational agent or a reward."""
import re
from xml.etree.ElementTree import Element, SubElement, tostring

VERSION = "voice-connection-v1"
SCRIPT = ("Hi. This is Ascend, your AI assistant. This is a short connection test that you requested. "
          "There is nothing you need to complete on this call. You can turn future test calls off in Ascend, "
          "under Player, Calling. Thank you. Goodbye.")
TERMINAL = {"completed", "busy", "no_answer", "failed", "canceled"}
ACTIVE = {"prepared", "submitting", "queued", "ringing", "in_progress", "unknown"}
PROVIDER_STATES = {"queued": "queued", "initiated": "queued", "ringing": "ringing", "in-progress": "in_progress",
                   "completed": "completed", "busy": "busy", "no-answer": "no_answer", "failed": "failed", "canceled": "canceled"}


def valid_number(number: str) -> bool:
    return bool(re.fullmatch(r"\+[1-9]\d{7,14}", number))


def twiml(script: str) -> str:
    root = Element("Response")
    SubElement(root, "Say").text = script
    SubElement(root, "Hangup")
    return tostring(root, encoding="unicode")


def live_reason(*, enabled: bool, consent: bool, operator: bool, target_valid: bool, linked: bool,
                verified: bool, provider_ready: bool, active: bool, calls_today: int, hour: int) -> str | None:
    for ok, reason in ((enabled, "live_disabled"), (operator, "operator_not_configured"),
                       (target_valid, "target_not_configured"), (linked, "phone_link_required"), (verified, "number_not_verified"),
                       (provider_ready, "provider_not_connected"), (consent, "consent_required"),
                       (not active, "call_already_active"), (calls_today < 1, "daily_test_limit"),
                       (9 <= hour < 21, "quiet_hours")):
        if not ok:
            return reason
    return None
