from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.extensions import db
from app.models import Event, Registration, User
from app.registrations.service import Result, cancel, register


def make_event(capacity=2, days=3):
    admin = User(name="Admin", email="a@example.com", role="admin", password_hash="x")
    db.session.add(admin)
    db.session.flush()
    event = Event(title="E", venue="V", capacity=capacity, created_by=admin.id,
                  starts_at=datetime.now() + timedelta(days=days))
    db.session.add(event)
    db.session.commit()
    return event


def make_students(n):
    users = [User(name=f"S{i}", email=f"s{i}@example.com", password_hash="x") for i in range(n)]
    db.session.add_all(users)
    db.session.commit()
    return users


def registered_count(event_id):
    return db.session.scalar(select(func.count()).select_from(Registration).where(
        Registration.event_id == event_id, Registration.status == "registered"))


def test_register_takes_a_place(app):
    event = make_event()
    (student,) = make_students(1)
    assert register(event.id, student.id) is Result.REGISTERED
    assert db.session.get(Event, event.id).seats_taken == 1


def test_event_never_goes_over_capacity(app):
    event = make_event(capacity=2)
    students = make_students(3)
    results = [register(event.id, s.id) for s in students]
    assert results == [Result.REGISTERED, Result.REGISTERED, Result.FULL]
    assert db.session.get(Event, event.id).seats_taken == 2
    assert registered_count(event.id) == 2


def test_same_student_cannot_register_twice(app):
    event = make_event()
    (student,) = make_students(1)
    register(event.id, student.id)
    assert register(event.id, student.id) is Result.ALREADY
    assert db.session.get(Event, event.id).seats_taken == 1


def test_cancel_gives_the_place_back_and_allows_registering_again(app):
    event = make_event(capacity=1)
    (student,) = make_students(1)
    register(event.id, student.id)
    assert cancel(event.id, student.id) is Result.CANCELLED
    assert db.session.get(Event, event.id).seats_taken == 0
    assert register(event.id, student.id) is Result.REGISTERED
    assert db.session.scalar(select(func.count()).select_from(Registration)) == 1


def test_cancel_when_not_registered(app):
    event = make_event()
    (student,) = make_students(1)
    assert cancel(event.id, student.id) is Result.NOT_REGISTERED


def test_past_event_is_closed(app):
    event = make_event(days=-1)
    (student,) = make_students(1)
    assert register(event.id, student.id) is Result.CLOSED


def test_register_page_flow(client):
    from conftest import signup
    event = make_event(capacity=1)
    signup(client)
    client.post(f"/events/{event.id}/register")
    assert b"You are registered" in client.get(f"/events/{event.id}").data
    assert b"My registrations" in client.get("/my/registrations").data
    client.post(f"/events/{event.id}/cancel")
    assert b"Register</button>" in client.get(f"/events/{event.id}").data
