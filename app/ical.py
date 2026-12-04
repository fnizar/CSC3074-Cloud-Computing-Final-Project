"""Builds an iCalendar (.ics) file for one event, written by hand (RFC 5545).

An .ics file is plain text that calendar apps (Google Calendar, Outlook, Apple
Calendar) can import. Each line is "NAME:value"; lines end with CRLF.
"""
from datetime import datetime, timedelta, timezone

EVENT_LENGTH = timedelta(hours=2)  # events have no end time in the database, so assume 2 hours


def escape_text(value):
    """Escape a text value as RFC 5545 section 3.3.11 requires:
    backslash → \\\\, semicolon → \\;, comma → \\,, newline → \\n."""
    value = (value or "").replace("\r\n", "\n").replace("\r", "\n")
    return (value.replace("\\", "\\\\").replace(";", "\\;")
                 .replace(",", "\\,").replace("\n", "\\n"))


def fold(line, limit=75):
    """Lines longer than 75 octets are split; each extra line starts with one space.
    Splits on whole UTF-8 characters so emoji and accents are never cut in half."""
    out, current, size = [], "", 0
    for char in line:
        char_size = len(char.encode("utf-8"))
        # The first line may hold `limit` octets; continuation lines hold limit-1 + the space.
        max_size = limit if not out else limit - 1
        if size + char_size > max_size:
            out.append(current)
            current, size = "", 0
        current += char
        size += char_size
    out.append(current)
    return "\r\n ".join(out)


def _local(dt):
    # "Floating" local time (no Z): shown at the same clock time in the attendee's calendar.
    return dt.strftime("%Y%m%dT%H%M%S")


def event_ics(event, host="campus-events", now=None):
    now = now or datetime.now(timezone.utc)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Campus Events//CSC3074//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:event-{event.id}@{host}",
        f"DTSTAMP:{now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART:{_local(event.starts_at)}",
        f"DTEND:{_local(event.starts_at + EVENT_LENGTH)}",
        f"SUMMARY:{escape_text(event.title)}",
        f"LOCATION:{escape_text(event.venue)}",
        f"DESCRIPTION:{escape_text(event.description or '')}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(fold(line) for line in lines) + "\r\n"
