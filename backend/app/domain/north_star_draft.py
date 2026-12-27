"""Three first drafts of a North Star, from what the Player cleared (ONB-03). A fixed, reviewed table; AI is not needed."""
from __future__ import annotations

MIN_CLEARED = 3
LATER_DAYS = 28
ONE: dict[str, str] = {
    "body": "Be strong and present for the people I love.", "mind": "Live calmly, with my attention my own.",
    "money": "Have enough, and spend it on what matters.", "relationships": "Be someone my people can count on.",
    "work": "Do work that helps someone.", "learning": "Keep making things, for the love of it.",
}
TWO: dict[frozenset[str], str] = {frozenset(k): v for k, v in {
    ("body", "mind"): "Feel at home in my own body and mind.", ("body", "money"): "Build a steady life I have the energy to enjoy.",
    ("body", "relationships"): "Be strong and present for the people I love.", ("body", "work"): "Do good work, with energy left for life.",
    ("body", "learning"): "Stay strong and curious.", ("mind", "money"): "Live simply, without worrying about money.",
    ("mind", "relationships"): "Be calm, and really there, with my people.", ("mind", "work"): "Do work that matters, and leave it at the door.",
    ("mind", "learning"): "Give my attention to what I love.", ("money", "relationships"): "Give my family a steady home.",
    ("money", "work"): "Earn well, doing something useful.", ("money", "learning"): "Have the freedom to keep learning.",
    ("relationships", "work"): "Do work my people can be glad of, and still come home to them.",
    ("relationships", "learning"): "Make things, and share them with my people.", ("work", "learning"): "Keep getting better at work that helps someone.",
}.items()}


def drafts(activity: dict[str, int]) -> list[str]:
    """`activity`: cleared plus touched quests per lane. Three short lines, most relevant first."""
    top = [k for k, n in sorted(activity.items(), key=lambda x: (-x[1], list(ONE).index(x[0]))) if n > 0][:3]
    out: list[str] = []
    for i, a in enumerate(top):
        for b in top[i + 1:]:
            out.append(TWO[frozenset((a, b))])
    out += [ONE[k] for k in top] + [ONE[k] for k in ("relationships", "work", "learning")]
    return list(dict.fromkeys(out))[:3]
