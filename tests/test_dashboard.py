"""D4 admin dashboard."""
import re

from app.extensions import db
from app.models import Registration, User
from app.registrations.service import cancel, check_in, register
from conftest import login, make_admin, signup
from helpers import add_event


def stat(page, label):
    match = re.search(r'stat__value">([^<]+)</span><span class="stat__label">' + re.escape(label), page)
    return match.group(1)


def students(n):
    users = [User(name=f"S{i}", email=f"s{i}@example.com", password_hash="x") for i in range(n)]
    db.session.add_all(users)
    db.session.commit()
    return users


def test_student_gets_403(client):
    signup(client)
    assert client.get("/admin").status_code == 403


def test_logged_out_visitor_is_sent_to_login(client):
    assert client.get("/admin").status_code == 302


def test_totals_are_correct(client):
    half = add_event("Half Full", capacity=4, days=2)
    full = add_event("Sold Out", capacity=2, days=5)
    past = add_event("Last Year", capacity=10, days=-30, seats_taken=0)
    s = students(5)
    register(half.id, s[0].id)
    register(half.id, s[1].id)                 # half: 2 of 4 = 50%
    register(full.id, s[2].id)
    register(full.id, s[3].id)                 # full: 2 of 2 = 100%
    register(half.id, s[4].id)
    cancel(half.id, s[4].id)                   # cancelled: not counted
    reg_id = db.session.scalar(db.select(Registration.id).where(Registration.user_id == s[2].id))
    check_in(reg_id)                           # 1 check-in (still a registration)
    # A registration for a past event still counts in the overall totals.
    db.session.add(Registration(event_id=past.id, user_id=s[0].id))
    past.seats_taken = 1
    db.session.commit()

    make_admin()
    login(client, email="admin@example.com", password="adminpass123")
    page = client.get("/admin").get_data(as_text=True)
    assert stat(page, "Upcoming events") == "2"
    assert stat(page, "Total registrations") == "5"
    assert stat(page, "Check-ins") == "1"
    assert stat(page, "Average fill rate") == "75%"        # (50% + 100%) / 2, past event excluded
    assert "Half Full" in page and "Sold Out" in page and "Last Year" not in page
    assert page.index("Half Full") < page.index("Sold Out")  # soonest first


def test_empty_dashboard(client):
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")
    page = client.get("/admin").get_data(as_text=True)
    assert stat(page, "Upcoming events") == "0" and stat(page, "Average fill rate") == "0%"
    assert "No upcoming events" in page
