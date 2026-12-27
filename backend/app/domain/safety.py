"""The help card (SAFE-01). A fixed list of phrases is checked in memory on the server; a match is never stored or logged.

The list and its wording need review by a mental-health professional before any public release.
It errs toward showing the card: offering help to someone who didn't need it costs little.
"""
from __future__ import annotations

import re

SAFETY_PHRASES_VERSION = "safety-1-unreviewed"
_PATTERNS = tuple(re.compile(p) for p in (
    r"\bkill(ing)? my ?self\b", r"\bend(ing)? (my (own )?life|it all)\b", r"\btak(e|ing) my (own )?life\b",
    r"\bsuicid(e|al)\b", r"\bwant(ed)? to die\b", r"\bwish i (was|were) dead\b", r"\bbetter off dead\b", r"\bbetter off without me\b",
    r"\b(hurt|harm|cut)(ing)? my ?self\b", r"\bself[- ]harm\b", r"\bno reason to live\b", r"\bdon'?t want to (live|be alive|wake up)\b",
    r"\bcan'?t go on( living| anymore| any more)?\b", r"\bnot worth living\b", r"\bmar jaana chaht[aie]\b", r"\bjeena nahi chaht[aie]\b",
))


def needs_help_card(*texts: str | None) -> bool:
    joined = " \n ".join(t for t in texts if t).lower().replace("’", "'")
    return any(p.search(joined) for p in _PATTERNS)
