"""Experimental, app-only JITAI policy. Pure decisions; no notifications, rewards or clinical inference.

This is a fixed, context-personalized policy, not a trained pJITAI/RL system.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

VERSION = "jitai-app-v2"
ACTIONS = ("none", "continue", "small_step", "guided_example", "alternate_format", "stretch", "acknowledge")


@dataclass(frozen=True)
class Attempt:
    cleared: bool
    feel: str = "unknown"
    engagement: int | None = None
    rating_explicit: bool = False

    def __post_init__(self):
        if type(self.cleared) is not bool or type(self.rating_explicit) is not bool:
            raise ValueError("Attempt flags must be boolean")
        if self.feel not in ("unknown", "right", "too_easy", "too_hard"):
            raise ValueError("Unknown effort rating")
        if self.engagement is not None and (type(self.engagement) is not int or not 1 <= self.engagement <= 5):
            raise ValueError("Engagement must be an integer from 1 to 5, or missing")


@dataclass(frozen=True)
class Context:
    task_id: str
    trigger: str = "entry"  # entry, stuck, smaller, completed, passive
    available_minutes: int | None = None
    energy: str = "unknown"  # explicit user input only
    foreground: bool = True
    quiet: bool = False
    busy_elsewhere: bool = False
    snoozed: bool = False
    proactive_opt_in: bool = False
    prompts_today: int = 0
    minutes_since_prompt: int | None = None
    fresh: bool = True
    missing_prerequisite: bool = False
    task_done: bool = False
    saved_routine_available: bool = False
    history: tuple[Attempt, ...] = ()

    def __post_init__(self):
        if self.task_id not in (*CARDS, "current_quest") or self.trigger not in ("entry", "stuck", "smaller", "completed", "passive"):
            raise ValueError("Unknown task or decision point")
        if self.available_minutes is not None and (type(self.available_minutes) is not int or not 0 <= self.available_minutes <= 240):
            raise ValueError("Available minutes must be an integer from 0 to 240, or missing")
        if (self.energy not in ("unknown", "low", "okay", "high")
                or type(self.prompts_today) is not int or self.prompts_today < 0):
            raise ValueError("Invalid state")
        for field in ("foreground", "quiet", "busy_elsewhere", "snoozed", "proactive_opt_in", "fresh",
                      "missing_prerequisite", "task_done", "saved_routine_available"):
            if type(getattr(self, field)) is not bool:
                raise ValueError(f"{field} must be boolean")
        if type(self.history) is not tuple or not all(isinstance(a, Attempt) for a in self.history):
            raise ValueError("Invalid count/history")
        if self.minutes_since_prompt is not None and (type(self.minutes_since_prompt) is not int or self.minutes_since_prompt < 0):
            raise ValueError("Prompt age cannot be negative")


@dataclass(frozen=True)
class TaskCard:
    lane: str
    title: str
    regular: tuple[str, ...]
    small: tuple[str, ...]
    example: tuple[str, ...]
    alternate: tuple[str, ...]
    stretch: tuple[str, ...]
    criterion: str
    default_minutes: int = 5
    small_minutes: int = 2
    stretch_minutes: int = 8
    needs_routine: bool = False     # training only: Ascend never makes up movements


# Small, inspectable support options. Workout reuses a saved routine, never prescribes new movements.
CARDS = {
    "sql_where": TaskCard("work", "Save one SQL query",
        ("In a text editor use employees(id, name, department).", "Write a SELECT for names where department = 'Sales'. Save the query."),
        ("Save this query: SELECT name FROM employees WHERE department = 'Sales';", "Explain in one sentence which rows it selects."),
        ("Toy table: Ana/Sales, Bo/Support. The Sales filter keeps Ana.", "Save SELECT name FROM employees WHERE department = 'Sales'; and its expected result: Ana."),
        ("Use two paper rows: Ana/Sales, Bo/Support. Cross out the row a Sales filter removes.", "Write the equivalent SELECT query beside them and save a photo or note."),
        ("Write a Sales filter that also sorts names alphabetically.", "Add a second query that counts Sales employees. Save both."),
        "One query and its expected result are saved; use toy data, not real employee data."),
    "purchase_review": TaskCard("money", "Review recent purchases privately",
        ("In your own notes, classify three recent purchases as essential or optional.", "Total those purchases; keep the amounts private."),
        ("Classify one recent purchase as essential or optional and save its amount privately.",),
        ("Example with toy data: bus fare is essential; a snack might be optional.", "Classify one real purchase in your private notes."),
        ("Draw two columns, essential and optional. Put one purchase in each if applicable.", "Save your private list."),
        ("Classify five recent purchases and total each group privately.",),
        "At least one purchase is classified and recorded privately; no account connection is needed."),
    "friendly_message": TaskCard("relationships", "Send one low-pressure hello",
        ("Choose someone you already intended to contact.", "Send a short hello in your usual messaging app; a reply is not required."),
        ("Send one short hello to a trusted person you already intended to contact.",),
        ("Example: 'Thinking of you. Hope your day is going okay—no rush to reply.'", "Adapt it honestly and send it yourself if you want to."),
        ("Send a brief voice hello instead of text, if that suits your existing relationship.",),
        ("Send a short check-in with one specific, considerate question; no response is required.",),
        "You send the message yourself; Ascend does not access contacts or send anything."),
    "saved_routine": TaskCard("body", "Use your saved workout routine",
        ("Use only your own previously saved, suitable routine.", "Do its next comfortable short block; stop if uncomfortable."),
        ("Use the smallest comfortable block of your own saved routine. No new exercise or intensity is added.",),
        ("Look at the instructions in your saved routine and do its smallest suitable block.",),
        ("Follow the written checklist for your saved routine instead of its timer view.",),
        ("Repeat the same saved block with attention to its existing cues. Do not add intensity.",),
        "You record the block you actually did; a missing saved routine means no recommendation.", needs_routine=True),
    "screen_break": TaskCard("mind", "Take a short screen-free break",
        ("Put your screen aside and rest comfortably or read on paper.",),
        ("Put your screen aside for a comfortable two-minute break.",),
        ("A simple option is to put the phone face down and sit comfortably without a screen.",),
        ("Use paper reading instead of the timer for your screen-free break.",),
        ("Take a screen-free break using the same activity you already prefer.",),
        "You record a break actually taken; this is not diagnosis or treatment."),
}


@dataclass(frozen=True)
class Decision:
    version: str
    decision_id: str
    context_hash: str
    timing: str
    action: str
    reason: str
    task_id: str
    lane: str
    minutes: int
    steps: tuple[str, ...]
    completion_check: str
    explicit_history_used: int


def decide(context: Context, card: TaskCard | None = None) -> Decision:
    card = card or CARDS.get(context.task_id)
    if card is None:
        raise ValueError("A current quest needs its own task card")
    fingerprint = hashlib.sha256(json.dumps({"context": asdict(context), "card": asdict(card)}, sort_keys=True).encode()).hexdigest()
    history = tuple(a for a in context.history if a.rating_explicit)

    def result(action: str, reason: str, minutes: int = 0, steps: tuple[str, ...] = ()):
        return Decision(VERSION, f"{VERSION}:{fingerprint[:16]}", fingerprint,
                        "withhold" if action == "none" else "now", action, reason, context.task_id, card.lane,
                        minutes, steps, card.criterion if action not in ("none", "acknowledge") else "",
                        len(history))

    # Stage 1: availability and burden. A user-requested response is distinct from an unsolicited prompt.
    if not context.foreground:
        return result("none", "background_out_of_scope")
    if context.quiet or context.busy_elsewhere or context.snoozed:
        return result("none", "respect_unavailability")
    if context.trigger == "passive" and not context.proactive_opt_in:
        return result("none", "no_proactive_permission")
    if context.trigger == "completed" and context.task_done:
        return result("acknowledge", "recognize_recorded_result", steps=("You recorded this step as done. You can finish for today.",))
    if context.task_done:
        return result("none", "do_not_repeat_completed_work")
    if not context.fresh or context.available_minutes is None:
        return result("none", "insufficient_current_context")
    if context.available_minutes < card.small_minutes:
        return result("none", "no_fitting_unit")
    if card.needs_routine and (not context.saved_routine_available or context.missing_prerequisite):
        return result("none", "saved_routine_required")
    if context.trigger not in ("stuck", "smaller"):
        if context.prompts_today >= 2:
            return result("none", "daily_burden_cap")
        if context.minutes_since_prompt is not None and context.minutes_since_prompt < 30:
            return result("none", "cooldown")

    # Stage 2: support type, with hard duration bounds. Explicit feedback alone affects personalization.
    if context.trigger == "stuck" or context.missing_prerequisite:
        return result("guided_example", "requested_help_or_missing_prerequisite", card.small_minutes, card.example)
    if context.trigger == "smaller" or context.energy == "low" or context.available_minutes < card.default_minutes:
        return result("small_step", "lower_effort_fits_now", card.small_minutes, card.small)
    recent = history[-2:]
    if len(recent) == 2 and all(a.engagement is not None and a.engagement <= 2 for a in recent):
        return result("alternate_format", "two_explicit_low_engagement_ratings", card.default_minutes, card.alternate)
    if (len(recent) == 2 and all(a.cleared and a.feel == "too_easy" for a in recent)
            and context.available_minutes >= card.stretch_minutes and context.energy != "low"):
        return result("stretch", "two_explicit_easy_clears", card.stretch_minutes, card.stretch)
    return result("continue", "fitting_default", card.default_minutes, card.regular)


def consistent_proposal(decision: Decision, proposal: object) -> bool:
    """The renderer may add rationale, but cannot alter the selected action, time or checked mechanics."""
    return (isinstance(proposal, dict) and proposal.get("action") == decision.action
            and type(proposal.get("minutes")) is int and proposal["minutes"] == decision.minutes
            and proposal.get("steps") == list(decision.steps)
            and isinstance(proposal.get("rationale"), str) and 1 <= len(proposal["rationale"]) <= 200)
