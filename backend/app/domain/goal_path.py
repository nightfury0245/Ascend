"""When a goal could arrive (PATH-01): always a range, built from the Player's own weeks, including weeks off.

A bootstrap: draw past weekly totals at random until the remaining minutes are covered, many times, and keep the
10th-85th percentile. A fixed seed per goal and day keeps the dates steady through the day. Starting values.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

PATH_VERSION = "path-1"
PACES: dict[str, tuple[str, float]] = {"lighter": ("Lighter", 0.6), "yours": ("Your pace", 1.0), "more": ("More time", 1.5)}
DRAWS, LOW, HIGH = 1500, 0.10, 0.85
FIRST_LOW, FIRST_HIGH = 0.03, 0.97        # a first guess is honest about being wide
MIN_WEEKS, MAX_WEEKS, CAP_WEEKS = 4, 8, 300
FIRST_GUESS = (0.0, 0.4, 0.8, 1.0, 1.2)   # shares of the lane's weekly minutes
DEFAULT_MILESTONE_MINUTES = 240


@dataclass(frozen=True)
class Forecast:
    low_weeks: int
    high_weeks: int


def weekly_basis(history: list[int], lane_target: int) -> tuple[list[float], bool]:
    """(weekly minutes to draw from, is it a first guess)."""
    if len(history) >= MIN_WEEKS:
        return [float(x) for x in history[-MAX_WEEKS:]], False
    return [f * max(10, lane_target) for f in FIRST_GUESS], True


def forecast(minutes_left: int, weeks: list[float], pace: float, seed: str, first_guess: bool) -> Forecast | None:
    """None when nothing has been logged: the app shows milestones without dates and doesn't say why."""
    if not any(weeks):
        return None
    if minutes_left <= 0:
        return Forecast(0, 0)
    rng, runs = random.Random(seed), []
    for _ in range(DRAWS):
        done = 0.0
        n = 0
        while done < minutes_left and n < CAP_WEEKS:
            done += rng.choice(weeks) * pace
            n += 1
        runs.append(n)
    runs.sort()
    lo, hi = (FIRST_LOW, FIRST_HIGH) if first_guess else (LOW, HIGH)
    return Forecast(runs[int(lo * DRAWS)], runs[min(DRAWS - 1, int(hi * DRAWS))])
