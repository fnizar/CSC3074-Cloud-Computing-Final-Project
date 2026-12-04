"""Human-friendly time labels for events, e.g. "Today" or "Starts in 3 days"."""
from datetime import datetime


def time_label(starts_at, now=None):
    """Label for an event start time compared with now (both naive local times).

    - already started (start time is now or earlier) → "Started"
    - later today        → "Today"
    - tomorrow           → "Tomorrow"
    - after that         → "Starts in N days" (counted in calendar days)
    """
    now = now or datetime.now()
    if starts_at <= now:
        return "Started"
    days = (starts_at.date() - now.date()).days
    if days == 0:
        return "Today"
    if days == 1:
        return "Tomorrow"
    return f"Starts in {days} days"
