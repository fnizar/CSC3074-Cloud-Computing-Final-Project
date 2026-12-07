"""Organiser contact and social links: strict checks on save, safe links on the event page."""
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.events.links import check_https_url
from app.extensions import db
from app.models import Event
from conftest import login, make_admin, signup
from helpers import add_event


def event_data(**overrides):
    data = {"title": "Cloud Night", "description": "Talks", "venue": "Hall A",
            "starts_at": (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M"),
            "capacity": "50"}
    data.update(overrides)
    return data


def login_admin(client):
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")


def create(client, **fields):
    return client.post("/admin/events/new", data=event_data(**fields))


# ---------- link checker ----------

@pytest.mark.parametrize("url", [
    "javascript:alert(1)",
    "JavaScript:alert(1)",
    "data:text/html,<script>alert(1)</script>",
    "http://instagram.com/club",
    "ftp://instagram.com/club",
    "//instagram.com/club",
    "instagram.com/club",
    "vbscript:msgbox(1)",
])
def test_bad_schemes_are_refused(url):
    with pytest.raises(ValueError):
        check_https_url(url, {"instagram.com"})
    with pytest.raises(ValueError):
        check_https_url(url)  # also for the website link, which allows any host


@pytest.mark.parametrize("url", [
    "https://evil.com/instagram.com",
    "https://instagram.com.evil.com/club",
    "https://notinstagram.com/club",
    "https://m.instagram.com/club",
    "https://instagram.com@evil.com/club",
    "https://user:pass@instagram.com/club",
    "https://instagram.com:8443/club",
])
def test_wrong_domains_are_refused(url):
    with pytest.raises(ValueError):
        check_https_url(url, {"instagram.com"})


@pytest.mark.parametrize("url", [
    "https://instagram.com/club",
    "https://www.instagram.com/club?hl=en",
    "https://INSTAGRAM.com/Club",
])
def test_good_links_pass(url):
    assert check_https_url(f"  {url} ", {"instagram.com"}) == url


def test_links_with_spaces_or_quotes_are_refused():
    for url in ['https://example.com/a b', 'https://example.com/"onmouseover=x', "https://example.com/\nx"]:
        with pytest.raises(ValueError):
            check_https_url(url)


# ---------- the admin form ----------

def test_javascript_link_is_rejected_by_the_form(client):
    login_admin(client)
    response = create(client, website_url="javascript:alert(document.cookie)")
    assert response.status_code == 200 and b"must start with https://" in response.data
    assert db.session.scalar(select(Event)) is None


def test_link_on_the_wrong_site_is_rejected_by_the_form(client):
    login_admin(client)
    response = create(client, facebook_url="https://evil.example/facebook")
    assert response.status_code == 200 and b"must be on facebook.com" in response.data
    assert db.session.scalar(select(Event)) is None


def test_bad_email_and_phone_are_rejected(client):
    login_admin(client)
    assert create(client, contact_email="not-an-email").status_code == 200
    response = create(client, contact_phone="+60 12<script>")
    assert response.status_code == 200 and b"digits, spaces" in response.data
    assert db.session.scalar(select(Event)) is None


def test_all_organiser_fields_are_saved(client):
    login_admin(client)
    response = create(
        client, organiser_name=" Cloud Club ", contact_email="club@example.com",
        contact_phone="+60 (3) 1234-5678", instagram_url="https://www.instagram.com/club",
        facebook_url="https://facebook.com/club", tiktok_url="https://tiktok.com/@club",
        x_url="https://x.com/club", linkedin_url="https://linkedin.com/company/club",
        website_url="https://club.example.org/events")
    assert response.status_code == 302
    event = db.session.scalar(select(Event))
    assert event.organiser_name == "Cloud Club"
    assert event.contact_phone == "+60 (3) 1234-5678"
    assert event.x_url == "https://x.com/club" and event.website_url == "https://club.example.org/events"


# ---------- event page ----------

def place_organiser(event, **fields):
    for name, value in fields.items():
        setattr(event, name, value)
    db.session.commit()
    return event


def test_organiser_card_links_are_safe(client):
    event = place_organiser(
        add_event(title="Club night"), organiser_name="Cloud Club", contact_email="club@example.com",
        contact_phone="+60 3-1234 5678", instagram_url="https://instagram.com/club",
        website_url="https://club.example.org")
    signup(client)
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert "Organiser" in body and "Cloud Club" in body
    assert 'href="mailto:club@example.com"' in body
    assert 'href="tel:+603-12345678"' in body
    for url in ("https://instagram.com/club", "https://club.example.org"):
        assert f'href="{url}" target="_blank" rel="noopener noreferrer nofollow"' in body


def test_event_without_organiser_details_has_no_card(client):
    event = add_event(title="Plain event")
    signup(client)
    assert 'class="card organiser"' not in client.get(f"/events/{event.id}").get_data(as_text=True)


def test_organiser_name_is_escaped(client):
    event = place_organiser(add_event(title="Escapes"), organiser_name="<script>alert(1)</script>")
    signup(client)
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body and "&lt;script&gt;" in body


def test_email_and_phone_are_hidden_from_logged_out_visitors(client):
    event = place_organiser(
        add_event(title="Club night"), organiser_name="Cloud Club", contact_email="club@example.com",
        contact_phone="+60 3-1234 5678", instagram_url="https://instagram.com/club",
        website_url="https://club.example.org")
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert "club@example.com" not in body and "1234 5678" not in body and "tel:" not in body
    assert "Log in to see contact details" in body and f"/login?next=/events/{event.id}" in body
    # Name, social links and website stay public.
    assert "Cloud Club" in body
    assert 'href="https://instagram.com/club"' in body and 'href="https://club.example.org"' in body

    signup(client)
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert 'href="mailto:club@example.com"' in body and "Log in to see contact details" not in body
