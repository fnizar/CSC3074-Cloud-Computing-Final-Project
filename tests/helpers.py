"""Small helpers shared by the tests for the extra features."""
from datetime import datetime, timedelta

from app.extensions import db
from app.models import Event, User


def owner():
    """An admin user to own events (created once per test database)."""
    user = db.session.scalar(db.select(User).where(User.email == "owner@example.com"))
    if user is None:
        user = User(name="Owner", email="owner@example.com", role="admin", password_hash="x")
        db.session.add(user)
        db.session.commit()
    return user


def add_event(title="Event", venue="Hall A", description=None, days=3, hours=0,
              capacity=10, seats_taken=0, starts_at=None):
    event = Event(
        title=title, venue=venue, description=description, capacity=capacity,
        seats_taken=seats_taken, created_by=owner().id,
        starts_at=starts_at or (datetime.now() + timedelta(days=days, hours=hours)),
    )
    db.session.add(event)
    db.session.commit()
    return event
