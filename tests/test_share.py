"""Share button, link-preview meta tags and the stable /events/<id>/poster link."""
import html
import re

import pytest

from app import storage
from app.extensions import db
from app.models import Event
from conftest import signup
from helpers import add_event
from test_posters import BUCKET, png_bytes, s3  # noqa: F401  (s3 is a fixture)


def meta(body, key):
    """Content of <meta property|name="key" content="...">, unescaped."""
    match = re.search(rf'<meta (?:property|name)="{re.escape(key)}" content="([^"]*)">', body)
    return html.unescape(match.group(1)) if match else None


def with_poster(event, key=None):
    event.poster_key = key or storage.poster_key(event.id, "poster.png")
    db.session.commit()
    return event


@pytest.fixture()
def local_files(app, tmp_path):
    app.instance_path = str(tmp_path)  # keep test posters out of the real instance/ folder
    return tmp_path


# ---------- event page is public, so shared links work ----------

def test_event_page_opens_without_logging_in(client):
    event = add_event(title="Open Day")
    response = client.get(f"/events/{event.id}")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Open Day" in body and "Log in to register" in body
    assert f"/login?next=/events/{event.id}" in body
    assert "Add to calendar" not in body and "Cancel my registration" not in body


def test_logged_in_student_still_gets_the_register_button(client):
    event = add_event(title="Open Day")
    signup(client)
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert "Log in to register" not in body and ">Register</button>" in body


def test_registering_still_needs_a_login(client):
    event = add_event(title="Open Day")
    response = client.post(f"/events/{event.id}/register")
    assert response.status_code == 302 and "/login" in response.headers["Location"]
    assert db.session.get(Event, event.id).seats_taken == 0


# ---------- link preview tags ----------

def test_open_graph_and_twitter_tags_have_the_right_content(client, local_files):
    long_text = "Learn cloud. " * 30  # 390 characters
    event = with_poster(add_event(title='Cloud "Night"', description=long_text))
    body = client.get(f"/events/{event.id}").get_data(as_text=True)

    assert meta(body, "og:title") == 'Cloud "Night"'
    assert meta(body, "og:type") == "website"
    assert meta(body, "og:url") == f"http://localhost/events/{event.id}"
    assert meta(body, "og:image") == f"http://localhost/events/{event.id}/poster"
    description = meta(body, "og:description")
    assert len(description) == 160 and description.endswith("…")
    assert long_text.startswith(description[:-1])
    assert meta(body, "twitter:card") == "summary_large_image"
    assert meta(body, "twitter:title") == 'Cloud "Night"'
    assert meta(body, "twitter:image") == f"http://localhost/events/{event.id}/poster"


def test_short_description_is_used_whole(client):
    event = add_event(title="Quiz", description="Teams of four.\n\nPrizes!")
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert meta(body, "og:description") == "Teams of four. Prizes!"


def test_event_without_description_or_poster_still_gets_a_preview(client):
    event = add_event(title="Quiz", venue="Grand Hall")
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert "Grand Hall" in meta(body, "og:description")
    assert meta(body, "og:image") is None and meta(body, "twitter:card") == "summary"


def test_absolute_urls_follow_the_request_host(client):
    event = add_event(title="Quiz")
    body = client.get(f"/events/{event.id}", base_url="http://cer-alb.example.com").get_data(as_text=True)
    assert meta(body, "og:url") == f"http://cer-alb.example.com/events/{event.id}"


# ---------- /events/<id>/poster ----------

def test_poster_link_serves_the_local_file(client, local_files):
    event = add_event(title="Poster")
    with_poster(event)
    storage.save(event.poster_key, png_bytes(), "image/png")
    response = client.get(f"/events/{event.id}/poster")
    assert response.status_code == 200 and response.data == png_bytes()


def test_poster_link_redirects_to_a_fresh_presigned_s3_link(client, s3):  # noqa: F811
    event = with_poster(add_event(title="Poster"))
    s3.put_object(Bucket=BUCKET, Key=event.poster_key, Body=png_bytes())
    response = client.get(f"/events/{event.id}/poster")
    assert response.status_code == 302
    location = response.headers["Location"]
    assert BUCKET in location and "X-Amz-Signature" in location and "X-Amz-Expires=300" in location


def test_poster_link_is_404_without_a_poster(client):
    event = add_event(title="No poster")
    assert client.get(f"/events/{event.id}/poster").status_code == 404
    assert client.get("/events/9999/poster").status_code == 404


# ---------- share button ----------

def test_share_area_has_a_plain_link_and_the_share_menu(client):
    event = add_event(title="Hack Day")
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    url = f"http://localhost/events/{event.id}"
    assert f'Share this event: <a href="{url}">{url}</a>' in body  # works without JavaScript
    assert 'aria-controls="share-menu-detail"' in body and "data-share-copy" in body
    assert "https://wa.me/?text=Hack%20Day%20%E2%80%93%20http%3A//localhost/events/" in body
    assert "https://t.me/share/url?url=http%3A//localhost/events/" in body
    assert "mailto:?subject=Hack%20Day&amp;body=" in body
    assert "js/share.js" in body


def test_calendar_button_sits_next_to_share_for_registered_students(client):
    event = add_event(title="Hack Day")
    signup(client)
    client.post(f"/events/{event.id}/register")
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    row = body.split('class="detail__share-row"', 1)[1].split("</div>\n    </div>", 1)[0]
    assert "Add to calendar" in row and "share__button" in row


def test_event_cards_have_their_own_share_button(client):
    first = add_event(title="One")
    second = add_event(title="Two")
    body = client.get("/").get_data(as_text=True)
    assert f'id="share-menu-event-{first.id}"' in body and f'id="share-menu-event-{second.id}"' in body
