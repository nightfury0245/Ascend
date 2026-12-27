"""Which lane a new quest or skill sounds like (LANE-03). A default in a form: it is never saved by itself."""
from __future__ import annotations

import re

from .enums import ATTRIBUTE_ORDER, PRIORITY_ORDER

LANE_KEYWORDS_VERSION = "kw-1"
KEYWORDS: dict[str, tuple[str, ...]] = {
    "body": ("gym", "run", "running", "walk", "yoga", "sleep", "diet", "steps", "workout", "stretch", "swim", "swimming", "doctor",
             "dentist", "strength", "marathon", "lift", "cycling", "cycle", "badminton", "cricket", "football", "eat", "weight", "bed",
             "fit", "fitness", "exercise", "nap", "meal", "protein", "train"),
    "mind": ("meditate", "meditation", "journal", "stress", "focus", "screen", "phone", "breathe", "breathing", "calm", "calmer",
             "mood", "gratitude", "scrolling", "anxiety", "unwind", "quiet"),
    "money": ("budget", "save", "saving", "savings", "invest", "investing", "sip", "expense", "expenses", "emi", "buy", "spend",
              "spending", "debt", "bill", "bills", "tax", "money", "rent", "₹"),
    "relationships": ("call", "mom", "mum", "dad", "family", "friend", "friends", "partner", "wife", "husband", "sister", "brother",
                      "parents", "kids", "son", "daughter", "date", "visit", "grandma", "grandpa", "together"),
    "work": ("job", "interview", "interviews", "client", "project", "volunteer", "care", "cook", "cooking", "clean", "cleaning", "exam",
             "mentor", "salary", "career", "promotion", "business", "startup", "cv", "resume", "meeting", "report", "colleague",
             "laundry", "assignment", "onboarding", "ship"),
    "learning": ("read", "reading", "book", "course", "learn", "learning", "language", "guitar", "piano", "practice", "paint",
                 "painting", "draw", "drawing", "study", "photography", "write", "song", "songs", "music", "spanish", "french", "knit"),
}
_WORD = re.compile(r"[a-z₹]+")


def score(title: str) -> dict[str, list[str]]:
    words = _WORD.findall(title.lower())
    return {a.value: [w for w in words if w in KEYWORDS[a.value]] for a in ATTRIBUTE_ORDER}


def suggest(title: str) -> tuple[str, str] | None:
    """(lane, reason) when one lane is a clear winner, else None."""
    hits = score(title)
    best = max(len(h) for h in hits.values())
    winners = [k for k, h in hits.items() if len(h) == best]
    if best == 0 or len(winners) != 1:
        return None
    return winners[0], f"matched “{hits[winners[0]][0]}”"


# The skill a word points at, so a quest typed in one line still builds something. No match: the quest builds the lane only.
SKILL_OF: dict[str, tuple[str, str]] = {w: (lane, skill) for (lane, skill), words in {
    ("body", "strength"): "gym strength lift", ("body", "endurance"): "run running walk steps swim swimming cycling cycle marathon badminton cricket football",
    ("body", "mobility"): "yoga stretch", ("body", "nutrition"): "diet eat meal protein", ("body", "sleep"): "sleep bed", ("body", "recovery"): "nap",
    ("mind", "focus"): "focus", ("mind", "digital_balance"): "screen phone scrolling", ("mind", "resilience"): "journal gratitude",
    ("money", "financial_discipline"): "budget save saving savings expense expenses spend spending bill bills buy debt emi rent",
    ("money", "investing"): "invest investing sip", ("money", "financial_literacy"): "tax",
    ("relationships", "family"): "mom mum dad family parents kids son daughter sister brother grandma grandpa", ("relationships", "friendship"): "friend friends",
    ("work", "earning_power"): "job interview interviews salary career promotion cv resume", ("work", "communication"): "report meeting client",
    ("work", "service"): "volunteer", ("work", "caregiving_home"): "care cook cooking clean cleaning laundry", ("work", "mentorship"): "mentor",
    ("work", "entrepreneurship"): "startup business", ("work", "creation"): "ship project",
    ("learning", "knowledge"): "read reading book study course", ("learning", "craft_hobbies"): "guitar piano photography knit practice music song songs",
    ("learning", "creativity"): "paint painting draw drawing write", ("learning", "languages"): "language spanish french",
}.items() for w in words.split()}


def skill_for(title: str, lane: str) -> str | None:
    return next((SKILL_OF[w][1] for w in _WORD.findall(title.lower()) if SKILL_OF.get(w, ("",))[0] == lane), None)


def strongest(priorities: dict[str, str]) -> str:
    return max((a.value for a in ATTRIBUTE_ORDER), key=lambda k: PRIORITY_ORDER.index(priorities.get(k, "maintain")))
