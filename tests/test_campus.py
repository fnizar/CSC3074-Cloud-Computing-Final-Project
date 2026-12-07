"""Campus map: the plan file, the building field on events, the event page map and /map."""
import json
from datetime import datetime, timedelta

from sqlalchemy import select

from app.campus import BUNDLED_FILE, building_choices, get_campus, load_campus
from app.extensions import db
from app.models import Event
from conftest import TestConfig, login, make_admin, signup
from helpers import add_event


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


def place(event, building_id, room=None, directions=None):
    event.building_id, event.room, event.directions = building_id, room, directions
    db.session.commit()
    return event


# ---------- the plan file ----------

def test_bundled_plan_has_six_to_eight_buildings_with_unique_ids(app):
    campus = get_campus()
    ids = [b["id"] for b in campus["buildings"]]
    assert 6 <= len(ids) <= 8 and len(set(ids)) == len(ids)
    assert campus["name"] == "Sunway University (sample)"
    assert campus["note"] == "Simplified sample plan, not to scale"
    assert campus["view_box"] == "0 0 1000 700"
    assert any("entrance" in m["name"].lower() for m in campus["landmarks"])
    assert campus["paths"]


def test_dropdown_choices_start_with_not_on_the_map(app):
    choices = building_choices()
    assert choices[0] == ("", "Not on the map")
    assert ("A", "A – Academic Block A") in choices


def test_campus_config_points_to_another_plan(tmp_path):
    from app import create_app

    plan = json.loads(BUNDLED_FILE.read_text(encoding="utf-8"))
    plan["buildings"] = [{"id": "X1", "name": "Test Tower", "shape": [[0, 0], [10, 0], [10, 10]],
                          "label_at": [5, 5]}]
    plan["name"] = "Example Polytechnic"
    del plan["short_name"]  # optional: falls back to the name
    path = tmp_path / "campus.json"
    path.write_text(json.dumps(plan), encoding="utf-8")

    class OtherPlan(TestConfig):
        CAMPUS_CONFIG = str(path)

    app = create_app(OtherPlan)
    with app.app_context():
        db.create_all()
        assert [b["id"] for b in get_campus()["buildings"]] == ["X1"]
        body = app.test_client().get("/map").get_data(as_text=True)
        assert "Test Tower" in body and "Academic Block A" not in body
        home = app.test_client().get("/").get_data(as_text=True)
        assert "Example Polytechnic · what's on" in home and "Sunway" not in home
        db.drop_all()


def test_home_page_names_the_campus_from_the_plan_file(client):
    assert get_campus()["short_name"] == "Sunway campus"
    assert "Sunway campus · what's on" in client.get("/").get_data(as_text=True)


def test_repeated_building_id_is_refused(tmp_path):
    plan = json.loads(BUNDLED_FILE.read_text(encoding="utf-8"))
    plan["buildings"].append(dict(plan["buildings"][0]))
    path = tmp_path / "campus.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    try:
        load_campus(path)
    except ValueError as error:
        assert "repeated" in str(error)
    else:
        raise AssertionError("a repeated building id should be refused")


# ---------- the admin form ----------

def test_unknown_building_id_is_rejected_by_the_form(client):
    login_admin(client)
    response = client.post("/admin/events/new", data=event_data(building_id="ZZ"))
    assert response.status_code == 200 and b"Not a valid choice" in response.data
    assert db.session.scalar(select(Event)) is None


def test_building_room_and_directions_are_saved(client):
    login_admin(client)
    response = client.post("/admin/events/new", data=event_data(
        building_id="C", room=" C-3-05 ", directions="Lift to Level 3."))
    assert response.status_code == 302
    event = db.session.scalar(select(Event))
    assert (event.building_id, event.room, event.directions) == ("C", "C-3-05", "Lift to Level 3.")


def test_event_without_a_building_is_still_allowed(client):
    login_admin(client)
    assert client.post("/admin/events/new", data=event_data(building_id="")).status_code == 302
    event = db.session.scalar(select(Event))
    assert event.building_id is None and event.room is None and event.directions is None


def test_edit_form_keeps_and_can_clear_the_building(client):
    login_admin(client)
    event = place(add_event(title="Edit me"), "B", room="B-1")
    page = client.get(f"/admin/events/{event.id}/edit").get_data(as_text=True)
    assert '<option selected value="B">' in page or '<option value="B" selected>' in page
    client.post(f"/admin/events/{event.id}/edit", data=event_data(title="Edit me", building_id=""))
    db.session.refresh(event)
    assert event.building_id is None


def test_room_longer_than_60_characters_is_rejected(client):
    login_admin(client)
    response = client.post("/admin/events/new", data=event_data(building_id="A", room="x" * 61))
    assert response.status_code == 200 and db.session.scalar(select(Event)) is None


# ---------- event page ----------

def test_detail_page_shows_the_map_with_the_building_highlighted(client):
    event = place(add_event(title="Hack Day", venue="Innovation Lab"), "C",
                  room="C-3-05", directions="Take the lift to Level 3.")
    signup(client)
    body = client.get(f"/events/{event.id}").get_data(as_text=True)
    assert 'class="campus-map campus-map--focus"' in body
    assert "campus-map__pin" in body and "Computing Centre highlighted" in body
    assert "Getting there" in body and "Take the lift to Level 3." in body
    assert "Room C-3-05" in body
    assert "<title id=\"venue-map-title\">" in body and "<desc id=\"venue-map-desc\">" in body


def test_detail_page_without_a_building_hides_the_map(client):
    event = add_event(title="Old style event")
    signup(client)
    response = client.get(f"/events/{event.id}")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "campus-map" not in body and "Finding the venue" not in body


def test_building_removed_from_the_plan_hides_the_map(client):
    event = place(add_event(title="Moved"), "GONE")
    signup(client)
    response = client.get(f"/events/{event.id}")
    assert response.status_code == 200 and "campus-map" not in response.get_data(as_text=True)


# ---------- /map ----------

def test_map_page_works_logged_out_and_links_every_building(client, app):
    body = client.get("/map").get_data(as_text=True)
    for building in get_campus()["buildings"]:
        assert f'href="/map?building={building["id"]}#building-events"' in body
    assert "<title id=\"campus-map-title\">" in body and "campus-map--focus" not in body
    assert 'class="building-list"' in body  # the same buildings as plain text


def test_map_building_filter_lists_only_that_buildings_upcoming_events(client):
    place(add_event(title="In A soon"), "A")
    place(add_event(title="Also in A", days=10), "A")
    place(add_event(title="In B", days=2), "B")
    place(add_event(title="A last week", days=-7), "A")
    add_event(title="No building")

    body = client.get("/map?building=A").get_data(as_text=True)
    assert "In A soon" in body and "Also in A" in body
    assert "In B" not in body and "A last week" not in body and "No building" not in body
    assert "Upcoming in A – Academic Block A" in body
    assert 'aria-current="true"' in body


def test_map_unknown_building_shows_a_message_not_an_error(client):
    response = client.get("/map?building=ZZ")
    assert response.status_code == 200
    assert "not on the map" in response.get_data(as_text=True)


def test_map_counts_upcoming_events_per_building(client):
    place(add_event(title="One"), "E")
    place(add_event(title="Two"), "E")
    body = client.get("/map").get_data(as_text=True)
    assert "E, Grand Hall: 2 upcoming events" in body


def test_nav_has_a_map_link(client):
    assert 'href="/map"' in client.get("/").get_data(as_text=True)
