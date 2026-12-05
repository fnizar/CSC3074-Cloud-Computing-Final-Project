from datetime import datetime

from sqlalchemy import func, select

from app.demo import DEMO_EVENTS, make_poster
from app.extensions import db
from app.models import Event, Registration, User
from conftest import make_admin


def seed(app):
    return app.test_cli_runner().invoke(args=["seed-demo"])


def count(model, *where):
    return db.session.scalar(select(func.count()).select_from(model).where(*where))


def test_seed_demo_needs_an_admin(app):
    result = seed(app)
    assert result.exit_code != 0 and "create-admin" in result.output


def test_seed_demo_creates_events_with_consistent_counts(app):
    make_admin()
    result = seed(app)
    assert result.exit_code == 0, result.output
    events = db.session.scalars(select(Event)).all()
    assert len(events) == len(DEMO_EVENTS)
    for event in events:
        active = count(Registration, Registration.event_id == event.id, Registration.status != "cancelled")
        assert event.seats_taken == active <= event.capacity
        assert event.poster_key and event.description
    assert any(e.seats_taken == e.capacity for e in events)                      # a full event
    assert any(0.8 <= e.seats_taken / e.capacity < 1 for e in events)            # almost full
    assert any(e.starts_at < datetime.now() for e in events)                     # past events
    assert count(Registration, Registration.status == "checked_in") > 0


def test_seed_demo_twice_adds_nothing(app):
    make_admin()
    seed(app)
    users, events = count(User), count(Event)
    seed(app)
    assert count(User) == users and count(Event) == events


def test_clean_demo_leaves_real_data_alone(app):
    admin = make_admin()
    real = Event(title="Real event", venue="Hall", capacity=5, created_by=admin.id,
                 starts_at=datetime(2030, 1, 1, 10))
    db.session.add(real)
    db.session.commit()
    seed(app)
    result = app.test_cli_runner().invoke(args=["clean-demo"])
    assert result.exit_code == 0, result.output
    assert [e.title for e in db.session.scalars(select(Event))] == ["Real event"]
    assert count(User) == 1


def test_poster_is_a_png():
    import io
    from PIL import Image
    data = make_poster("Test Event With A Long Title", "Hall A", datetime(2030, 1, 1, 9), ("#1E3A8A", "#F59E0B"))
    assert data[:4] == b"\x89PNG"
    assert Image.open(io.BytesIO(data)).size == (1200, 675)


def test_clean_demo_also_removes_old_style_demo_events(app):
    admin = make_admin()
    db.session.add(Event(title="Old demo", venue="V", capacity=5, created_by=admin.id,
                         starts_at=datetime(2030, 1, 1, 10),
                         description="Talk.\n\nDemo data: remove with flask clean-demo."))
    db.session.commit()
    app.test_cli_runner().invoke(args=["clean-demo"])
    assert count(Event) == 0
