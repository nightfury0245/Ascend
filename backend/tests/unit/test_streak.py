from datetime import date, timedelta

from app.domain.streak import streak

T = date(2026, 12, 31)


def days(*ago):
    return {T - timedelta(days=n) for n in ago}


def run(counted, rest=()):
    s = streak(T, days(*counted), days(*rest))
    return s["current"], s["longest"], s["repair"]


def test_counts_days_once_and_today_is_not_missed_yet():
    assert run([]) == (0, 0, None)
    assert run([0]) == (1, 1, None)
    assert run([1, 2, 3]) == (3, 3, None)
    assert run([0, 1, 2, 3]) == (4, 4, None)


def test_rest_and_breaks_hold_the_run_without_adding():
    assert run([6, 7], rest=[1, 2, 3, 4, 5]) == (2, 2, None)
    assert run([0, 6, 7], rest=[1, 2, 3, 4, 5]) == (3, 3, None)


def test_repair_is_offered_for_48_hours_then_the_run_restarts():
    assert run([2, 3, 4]) == (0, 3, 3)
    assert run([3, 4, 5]) == (0, 3, 3)
    assert run([4, 5, 6]) == (0, 3, None)
    assert run([0, 3, 4, 5]) == (4, 4, None)
    assert run([0, 4, 5, 6]) == (1, 3, None)


def test_one_repair_per_seven_days():
    assert run([2, 3, 5, 6]) == (0, 4, None)           # repaired 3 days ago
    assert run([0, 2, 3, 5, 6]) == (1, 4, None)
    assert run([0, 2, 3, 4, 5, 6, 7, 9]) == (8, 8, None)  # 7 days between repairs
