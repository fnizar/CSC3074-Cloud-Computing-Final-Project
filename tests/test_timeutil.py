"""D2 human time labels."""
from datetime import datetime

from app.timeutil import time_label

NOW = datetime(2026, 12, 10, 9, 0)


def test_later_today():
    assert time_label(datetime(2026, 12, 10, 18, 30), NOW) == "Today"


def test_tomorrow_even_if_less_than_24_hours_away():
    assert time_label(datetime(2026, 12, 11, 8, 0), NOW) == "Tomorrow"


def test_several_days_away():
    assert time_label(datetime(2026, 12, 13, 9, 0), NOW) == "Starts in 3 days"


def test_next_year():
    assert time_label(datetime(2027, 1, 9, 12, 0), NOW) == "Starts in 30 days"


def test_already_started():
    assert time_label(datetime(2026, 12, 10, 8, 59), NOW) == "Started"
    assert time_label(datetime(2026, 12, 10, 9, 0), NOW) == "Started"
    assert time_label(datetime(2026, 12, 1, 9, 0), NOW) == "Started"
