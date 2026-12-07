"""'Interested' likes: toggle, no duplicates, login and CSRF required, counts, sorting, dashboard."""
import re

import pytest
from sqlalchemy import func, select

from app import create_app
from app.extensions import db
from app.likes import likes_for, toggle_like
from app.models import EventLike, User
from conftest import TestConfig, login, make_admin, signup
from helpers import add_event


def likes_in_db(event_id=None):
    query = select(func.count(EventLike.id))
    if event_id is not None:
        query = query.where(EventLike.event_id == event_id)
    return db.session.scalar(query)


def user(email):
    return db.session.scalar(select(User).where(User.email == email))


def like(client, event_id, json=True, **form):
    headers = {"Accept": "application/json"} if json else {}
    return client.post(f"/events/{event_id}/like", data=form, headers=headers)


# ---------- toggling ----------

def test_like_then_unlike(client):
    event = add_event(title="Talk")
    signup(client)
    first = like(client, event.id)
    assert first.status_code == 200 and first.get_json() == {"liked": True, "count": 1}
    assert likes_in_db(event.id) == 1
    second = like(client, event.id)
    assert second.get_json() == {"liked": False, "count": 0}
    assert likes_in_db(event.id) == 0


def test_double_like_gives_one_row(app):
    event = add_event(title="Talk")
    student = User(name="S", email="s@example.com", role="student", password_hash="x")
    db.session.add(student)
    db.session.commit()
    # A like row already exists (as if another request got there a moment earlier) ...
    db.session.add(EventLike(event_id=event.id, user_id=student.id))
    db.session.commit()
    # ... and a second INSERT for the same pair is stopped by the UNIQUE constraint.
    db.session.add(EventLike(event_id=event.id, user_id=student.id))
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
    assert likes_in_db(event.id) == 1


def test_racing_like_is_treated_as_already_liked(app, monkeypatch):
    """If the row appears between the DELETE and the INSERT, toggle_like still reports 'liked'."""
    event = add_event(title="Talk")
    student = User(name="S", email="s@example.com", role="student", password_hash="x")
    db.session.add(student)
    db.session.commit()

    import app.likes as likes_module
    real_execute = db.session.execute

    def execute_then_race(statement, *args, **kwargs):
        result = real_execute(statement, *args, **kwargs)
        if statement.__class__.__name__ == "Delete":
            # Another request inserts the same like right now, in its own connection.
            with db.engine.begin() as other:
                other.execute(EventLike.__table__.insert().values(event_id=event.id, user_id=student.id))
        return result

    monkeypatch.setattr(likes_module.db.session, "execute", execute_then_race)
    liked, count = toggle_like(event.id, student.id)
    monkeypatch.undo()
    assert liked is True and count == 1 and likes_in_db(event.id) == 1


def test_counts_are_per_event_and_per_user(client):
    one, two = add_event(title="One"), add_event(title="Two")
    for email in ("a@example.com", "b@example.com", "c@example.com"):
        signup(client, email=email)
        like(client, one.id)
        client.post("/logout")
    signup(client, email="d@example.com")
    like(client, two.id)

    summary = likes_for([one, two], user("d@example.com"))
    assert summary["counts"] == {one.id: 3, two.id: 1}
    assert summary["mine"] == {two.id}


# ---------- login and CSRF ----------

def test_like_needs_a_login(client):
    event = add_event(title="Talk")
    response = like(client, event.id, json=False)
    assert response.status_code == 302 and "/login" in response.headers["Location"]
    assert likes_in_db() == 0


def test_like_needs_the_csrf_token():
    class WithCsrf(TestConfig):
        WTF_CSRF_ENABLED = True

    app = create_app(WithCsrf)
    with app.app_context():
        db.create_all()
        event = add_event(title="Talk")
        client = app.test_client()
        page = client.get("/signup").get_data(as_text=True)
        token = re.search(r'name="csrf_token" type="hidden" value="([^"]+)"', page).group(1)
        client.post("/signup", data={"name": "S", "email": "s@example.com", "password": "password123",
                                     "confirm": "password123", "csrf_token": token})

        assert client.post(f"/events/{event.id}/like").status_code == 400  # no token
        assert likes_in_db() == 0
        page = client.get(f"/events/{event.id}").get_data(as_text=True)
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        ok = client.post(f"/events/{event.id}/like", data={"csrf_token": token},
                         headers={"Accept": "application/json"})
        assert ok.status_code == 200 and likes_in_db() == 1
        db.session.remove()
        db.drop_all()


def test_like_on_a_missing_event_is_404(client):
    signup(client)
    assert like(client, 9999).status_code == 404


# ---------- works without JavaScript ----------

def test_plain_form_post_redirects_back(client):
    event = add_event(title="Talk")
    signup(client)
    response = like(client, event.id, json=False, next="/?sort=popular")
    assert response.status_code == 302 and response.headers["Location"] == "/?sort=popular"
    response = like(client, event.id, json=False)
    assert response.headers["Location"] == f"/events/{event.id}"
    response = like(client, event.id, json=False, next="https://evil.example/")
    assert "evil.example" not in response.headers["Location"]


# ---------- pages ----------

def test_detail_page_shows_the_heart_and_count(client):
    event = add_event(title="Talk")
    signup(client)
    like(client, event.id)
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert f'action="/events/{event.id}/like"' in body
    assert 'aria-pressed="true"' in body and '<span class="like__count">1</span>' in body


def test_logged_out_visitors_see_the_count_and_a_login_link(client):
    event = add_event(title="Talk")
    signup(client)
    like(client, event.id)
    client.post("/logout")
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert '<span class="like__count">1</span> interested' in body
    assert f'href="/login?next=/events/{event.id}">Log in to like' in body
    assert f'action="/events/{event.id}/like"' not in body
    cards = client.get("/").get_data(as_text=True)
    assert f"/login?next=/" in cards and "Log in to like Talk" in cards


def test_event_cards_have_the_like_button(client):
    event = add_event(title="Talk")
    signup(client)
    body = client.get("/").get_data(as_text=True)
    assert f'action="/events/{event.id}/like"' in body and "like--overlay" in body


def test_most_popular_sort_orders_by_like_count(client):
    quiet = add_event(title="Quiet", days=1)
    busy = add_event(title="Busy", days=5)
    middle = add_event(title="Middle", days=3)
    for n, (event, likes) in enumerate([(busy, 3), (middle, 1)]):
        for i in range(likes):
            signup(client, email=f"u{n}{i}@example.com")
            like(client, event.id)
            client.post("/logout")

    by_date = client.get("/").get_data(as_text=True)
    assert by_date.index("Quiet") < by_date.index("Middle") < by_date.index("Busy")
    popular = client.get("/?sort=popular").get_data(as_text=True)
    assert popular.index(">Busy<") < popular.index(">Middle<") < popular.index(">Quiet<")
    assert '<option value="popular" selected>' in popular
    assert quiet.id  # still listed with no likes


def test_dashboard_has_an_interested_column(client):
    event = add_event(title="Talk")
    signup(client)
    like(client, event.id)
    client.post("/logout")
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")
    body = client.get("/admin").get_data(as_text=True)
    assert '<th scope="col">Interested</th>' in body
    row = body.split(">Talk<", 1)[1].split("</tr>", 1)[0]
    assert "<td>1</td>" in row


def test_deleting_an_event_deletes_its_likes(client):
    event = add_event(title="Talk")
    signup(client)
    like(client, event.id)
    db.session.delete(db.session.get(type(event), event.id))
    db.session.commit()
    assert likes_in_db() == 0
