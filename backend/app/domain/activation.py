"""Act I first-session activation: the stage machine and the interaction-event allow-list.

Pure Python. See docs/vision/FIRST_SESSION_ACTIVATION.md and docs/data/INTERACTION_TELEMETRY_CONTRACT.md.
Stages are facts about what happened, never labels about the person.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import current_lane

JOURNEY_VERSION = "act1-v1"
SCHEMA_VERSION = 1

STAGES = ("initialized", "activation_landing_seen", "mission_choice_opened", "mission_selected", "quest_opened",
          "quest_started", "outcome_recorded", "receipt_seen", "activated")
EXITED = "exited"
ALL_STAGES = STAGES + (EXITED,)
DONE = {"activated", EXITED}          # the rail is gone in these stages

# event name -> the stage it moves the player to (None: recorded, moves nothing)
EVENTS: dict[str, str | None] = {
    "activation.landing_viewed": "activation_landing_seen",
    "activation.primary_cta_impressed": "mission_choice_opened",
    "activation.primary_cta_activated": "mission_selected",
    "activation.alternative_selected": "mission_selected",
    "activation.lane_explained": None,
    "activation.target_saved": "activated",
    "activation.target_skipped": "activated",
    "activation.exited": EXITED,
    "quest.opened": "quest_opened",
    "quest.started": "quest_started",
    "quest.outcome_recorded": "outcome_recorded",
    "reward.receipt_viewed": "receipt_seen",
    "ui.error_presented": None,
    # setup and planning: recorded apart from quest attempts, never evidence (ACTIVATION_CORRECTION_2026-11-10)
    "setup.scan_opened": None,
    "setup.scan_skipped": None,
    "setup.cv_added": None,
    "setup.cv_removed": None,
    "setup.route_drafted": None,
    "setup.route_accepted": None,
    "setup.notice_dismissed": None,
}
SERVER_ONLY = frozenset(k for k in EVENTS if k.startswith("setup.") and k != "setup.scan_opened")
# What an event can be counted as. Only `attempt` events describe quest work, and only an accepted
# outcome is engagement; `setup` events are preparation and must never feed engagement or reward metrics.
EVENT_CLASSES = ("journey", "setup", "attempt", "reward", "ui")
_CLASS_BY_PREFIX = {"activation": "journey", "setup": "setup", "quest": "attempt", "reward": "reward", "ui": "ui"}
SCREENS = ("status", "activation", "quest_brief", "quest_focus", "quest_debrief", "quest_reward", "scan", "settings")
CTAS = ("start_mission", "choose_alternative", "continue_mission", "exit_tutorial", "explain_lane", "save_target",
        "skip_target", "next_mission", "scan_career", "scan_body", "upload_cv", "skip_cv", "dismiss_notice")
RESULTS = ("shown", "accepted", "declined", "completed", "deferred", "error", "dismissed")
REASONS = ("different_lane", "too_long", "not_today", "prefer_dashboard", "know_the_app", "other",
           "network", "server", "validation")
SUBJECTS = ("quest", "goal")
CONTEXT_KEYS = ("lane", "quest_kind", "effort_band", "entry_point", "outcome", "ui_version", "route_source", "has_cv",
                "has_note")
QUEST_EVENTS = ("quest.opened", "quest.started", "quest.outcome_recorded", "reward.receipt_viewed")


def event_class(event: str) -> str:
    return _CLASS_BY_PREFIX[event.split(".", 1)[0]]


@dataclass(frozen=True)
class Facts:
    """What the server knows when an event arrives."""
    is_activation_quest: bool = False   # the event's subject is the player's Act I quest
    quest_started: bool = False
    quest_done: bool = False


def rank(stage: str) -> int:
    return len(STAGES) if stage == EXITED else STAGES.index(stage)


def advance(stage: str, target: str) -> str:
    """Forward only: an older or repeated event never moves a player back."""
    if stage in DONE:
        return stage
    if target == EXITED:
        return EXITED
    return target if rank(target) > rank(stage) else stage


def transition(stage: str, event: str, facts: Facts) -> str:
    """The stage after `event`. Events whose facts don't hold are recorded but move nothing."""
    target = EVENTS[event]
    if target is None:
        return stage
    if event in QUEST_EVENTS and not facts.is_activation_quest:
        return stage
    if event == "quest.started" and not (facts.quest_started or facts.quest_done):
        return stage
    if event == "quest.outcome_recorded" and not facts.quest_done:
        return stage
    if event == "reward.receipt_viewed" and rank(stage) < rank("outcome_recorded"):
        return stage
    if event in ("activation.target_saved", "activation.target_skipped") and rank(stage) < rank("receipt_seen"):
        return stage
    if event in ("activation.primary_cta_activated", "activation.alternative_selected"):
        return stage   # only choosing a mission (which creates the quest) moves this; see services.activation
    return advance(stage, target)


def validate_context(ctx: dict, lanes: set[str]) -> str | None:
    """Return an error message, or None when the context holds only allow-listed, short, safe values."""
    for k, v in ctx.items():
        if k not in CONTEXT_KEYS:
            return f"context field {k!r} is not allowed"
        if not isinstance(v, str) or len(v) > 32:
            return f"context field {k!r} must be a short string"
        if k == "lane" and current_lane(v) not in lanes:
            return "unknown lane"
    return None
