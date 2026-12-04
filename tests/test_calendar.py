"""D3 add-to-calendar (.ics) files."""
import re
from datetime import datetime

from app.extensions import db
from app.ical import escape_text, event_ics, fold
from app.models import Event, User
from app.registrations.service import cancel, register
from conftest import login, make_admin, signup
from helpers import add_event


def student_id(email="student@example.com"):
    return db.session.scalar(db.select(User.id).where(User.email == email))


def test_escaping_follows_the_icalendar_rules():
    assert escape_text("a,b;c\\d\ne\r\nf") == "a\\,b\\;c\\\\d\\ne\\nf"


def test_long_lines_are_folded_at_75_octets():
    line = "DESCRIPTION:" + "x" * 200
    folded = fold(line)
    parts = folded.split("\r\n")
    assert all(len(p.encode()) <= 75 for p in parts)
    assert all(p.startswith(" ") for p in parts[1:])
    assert folded.replace("\r\n ", "") == line


def test_folding_never_splits_a_multibyte_character():
    line = "SUMMARY:" + "é" * 80
    for part in fold(line).split("\r\n"):
        part.encode("utf-8").decode("utf-8")  # would fail on a cut character
        assert len(part.encode()) <= 75


def test_ics_has_the_required_fields(app):
    event = add_event("Cloud, Night; 2026", venue="Hall A, Level 2", description="Line one\nLine two",
                      starts_at=datetime(2026, 12, 20, 19, 30))
    body = event_ics(event)
    assert body.startswith("BEGIN:VCALENDAR\r\n") and body.endswith("END:VCALENDAR\r\n")
    assert "\r\nVERSION:2.0\r\n" in body and "PRODID:" in body
    assert f"UID:event-{event.id}@" in body
    assert re.search(r"\r\nDTSTAMP:\d{8}T\d{6}Z\r\n", body)
    assert "\r\nDTSTART:20261220T193000\r\n" in body
    assert "\r\nDTEND:20261220T213000\r\n" in body          # assumed 2 hours long
    assert "\r\nSUMMARY:Cloud\\, Night\\; 2026\r\n" in body
    assert "\r\nLOCATION:Hall A\\, Level 2\r\n" in body
    assert "\r\nDESCRIPTION:Line one\\nLine two\r\n" in body


def test_registered_student_can_download(client):
    event = add_event("Cloud Night")
    signup(client)
    register(event.id, student_id())
    response = client.get(f"/events/{event.id}/calendar.ics")
    assert response.status_code == 200
    assert response.mimetype == "text/calendar"
    assert "attachment" in response.headers["Content-Disposition"]
    assert b"SUMMARY:Cloud Night" in response.data


def test_student_who_is_not_registered_gets_403(client):
    event = add_event()
    signup(client)
    assert client.get(f"/events/{event.id}/calendar.ics").status_code == 403


def test_cancelled_student_gets_403(client):
    event = add_event()
    signup(client)
    register(event.id, student_id())
    cancel(event.id, student_id())
    assert client.get(f"/events/{event.id}/calendar.ics").status_code == 403


def test_admin_can_download_any_event(client):
    event = add_event()
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")
    assert client.get(f"/events/{event.id}/calendar.ics").status_code == 200


def test_logged_out_visitor_is_sent_to_login(client):
    event = add_event()
    response = client.get(f"/events/{event.id}/calendar.ics")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_detail_page_shows_add_to_calendar_only_when_registered(client):
    event = add_event()
    signup(client)
    assert b"Add to calendar" not in client.get(f"/events/{event.id}").data
    register(event.id, student_id())
    assert b"Add to calendar" in client.get(f"/events/{event.id}").data
