from datetime import datetime, timedelta

from sqlalchemy import select

from app.extensions import db
from app.models import Event, Registration
from conftest import login, make_admin, signup


def future(days=7):
    return (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")


def event_data(**overrides):
    data = {"title": "Cloud Night", "description": "Talks", "venue": "Hall A",
            "starts_at": future(), "capacity": "50"}
    data.update(overrides)
    return data


def login_admin(client):
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")


def test_admin_can_create_event(client):
    login_admin(client)
    response = client.post("/admin/events/new", data=event_data())
    assert response.status_code == 302
    event = db.session.scalar(select(Event))
    assert event.title == "Cloud Night" and event.capacity == 50 and event.seats_taken == 0


def test_student_cannot_create_event(client):
    signup(client)
    assert client.post("/admin/events/new", data=event_data()).status_code == 403
    assert db.session.scalar(select(Event)) is None


def test_logged_out_user_is_sent_to_login(client):
    response = client.get("/admin/events/new")
    assert response.status_code == 302 and "/login" in response.headers["Location"]


def test_event_in_the_past_is_rejected(client):
    login_admin(client)
    past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    response = client.post("/admin/events/new", data=event_data(starts_at=past))
    assert response.status_code == 200 and b"must start in the future" in response.data


def test_list_shows_only_upcoming_events(client, app):
    admin = make_admin()
    db.session.add_all([
        Event(title="Future Fest", venue="X", starts_at=datetime.now() + timedelta(days=2),
              capacity=10, created_by=admin.id),
        Event(title="Old Party", venue="Y", starts_at=datetime.now() - timedelta(days=2),
              capacity=10, created_by=admin.id),
    ])
    db.session.commit()
    page = client.get("/").data
    assert b"Future Fest" in page and b"Old Party" not in page
    assert b"10 of 10 places left" in page


def test_capacity_cannot_drop_below_registrations(client):
    login_admin(client)
    client.post("/admin/events/new", data=event_data(capacity="5"))
    event = db.session.scalar(select(Event))
    event.seats_taken = 3
    db.session.commit()
    response = client.post(f"/admin/events/{event.id}/edit", data=event_data(capacity="2"))
    assert b"capacity cannot be lower" in response.data
    assert db.session.get(Event, event.id).capacity == 5


def test_delete_event_removes_its_registrations(client):
    login_admin(client)
    client.post("/admin/events/new", data=event_data())
    event = db.session.scalar(select(Event))
    db.session.add(Registration(event_id=event.id, user_id=1))
    db.session.commit()
    assert client.post(f"/admin/events/{event.id}/delete").status_code == 302
    assert db.session.scalar(select(Event)) is None
    assert db.session.scalar(select(Registration)) is None
