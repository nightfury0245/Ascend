"""Showing-up streak (CP-23) and its repair window (CP-24). Computed from records each time, so a retry can't add a day."""
from datetime import date, timedelta

STREAK_RULE_VERSION = "showing-up-v1"
MIN_MINUTES = 2          # shortcut: one minimum for everyone, until players can choose their own (CP-07)
REPAIR_DAYS = 2          # 48 hours after a missed day
REPAIR_EVERY_DAYS = 7


def streak(today: date, counted: set[date], rest: set[date]) -> dict:
    """counted: days with a small real action. rest: planned rest and break days, which hold the run without adding to it."""
    run = longest = missed = 0
    repaired: date | None = None

    def repairable(d: date) -> bool:
        return 0 < missed <= REPAIR_DAYS and (repaired is None or (d - repaired).days >= REPAIR_EVERY_DAYS)

    d = min(counted, default=today)
    while d <= today:
        if d in counted:
            if repairable(d):
                repaired = d
            elif missed:
                run = 0
            run, missed = run + 1, 0
            longest = max(longest, run)
        elif d != today and d not in rest:
            missed += 1
        d += timedelta(days=1)
    return {"current": 0 if missed else run, "longest": longest, "today": today in counted,
            "repair": run if run > 1 and today not in rest and repairable(today) else None, "rule": STREAK_RULE_VERSION}
