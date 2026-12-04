"""D1 search and filter, and D2 past events page."""
from datetime import datetime, timedelta

from helpers import add_event


def titles(client, query=""):
    page = client.get("/" + query).get_data(as_text=True)
    return {t for t in ("Cloud Night", "Robotics Expo", "Jazz Evening", "Full House") if t in page}, page


def seed():
    add_event("Cloud Night", venue="Hall A", description="Talks about AWS", days=2)
    add_event("Robotics Expo", venue="Engineering Lab", days=10)
    add_event("Jazz Evening", venue="Auditorium", description="Live music on the cloud deck", days=30)
    add_event("Full House", venue="Room 1", days=5, capacity=3, seats_taken=3)


def test_no_filters_shows_every_upcoming_event(client):
    seed()
    found, page = titles(client)
    assert found == {"Cloud Night", "Robotics Expo", "Jazz Evening", "Full House"}
    assert "<strong>4</strong> events found" in page and "Clear filters" not in page


def test_text_search_matches_title_venue_and_description(client):
    seed()
    assert titles(client, "?q=robotics")[0] == {"Robotics Expo"}            # title, any case
    assert titles(client, "?q=auditorium")[0] == {"Jazz Evening"}           # venue
    assert titles(client, "?q=cloud")[0] == {"Cloud Night", "Jazz Evening"}  # title + description
    found, page = titles(client, "?q=cloud")
    assert "<strong>2</strong> events found" in page and "Clear filters" in page


def test_text_search_treats_like_wildcards_as_text(client):
    seed()
    found, page = titles(client, "?q=%25")   # a search for "%" must not match everything
    assert found == set() and "No events match your search" in page


def test_date_range_filter(client):
    seed()
    start = (datetime.now() + timedelta(days=4)).strftime("%Y-%m-%d")
    end = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d")
    # "to" includes the whole end day, so the event 10 days away is found.
    assert titles(client, f"?from={start}&to={end}")[0] == {"Robotics Expo", "Full House"}
    assert titles(client, f"?from={start}")[0] == {"Robotics Expo", "Full House", "Jazz Evening"}
    assert titles(client, f"?to={start}")[0] == {"Cloud Night"}


def test_places_left_filter_hides_full_events(client):
    seed()
    found, _ = titles(client, "?available=1")
    assert "Full House" not in found and len(found) == 3


def test_bad_dates_are_ignored_not_errors(client):
    seed()
    response = client.get("/?from=not-a-date&to=2026-13-45")
    assert response.status_code == 200
    assert "<strong>4</strong> events found" in response.get_data(as_text=True)


def test_filters_stay_in_the_form(client):
    seed()
    page = client.get("/?q=jazz&available=1").get_data(as_text=True)
    assert 'value="jazz"' in page and 'name="available" value="1" checked' in page


def test_past_events_page_shows_only_past_events_newest_first(client):
    add_event("Old Party", days=-10)
    add_event("Last Week Talk", days=-7)
    add_event("Future Fest", days=4)
    page = client.get("/events/past").get_data(as_text=True)
    assert "Future Fest" not in page
    assert page.index("Last Week Talk") < page.index("Old Party")   # newest first
    assert "Register</button>" not in page                         # read-only


def test_past_events_are_not_on_the_home_page(client):
    add_event("Old Party", days=-1)
    assert "Old Party" not in client.get("/").get_data(as_text=True)
