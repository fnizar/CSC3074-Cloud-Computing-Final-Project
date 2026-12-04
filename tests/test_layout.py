"""Layout: footer instance line and admin-only navigation."""
from conftest import login, make_admin, signup
from helpers import add_event

ADMIN_LINKS = [b'href="/admin"', b'href="/admin/events/new"', b'href="/admin/checkin"']


def test_footer_keeps_the_instance_line_on_every_page(client):
    event = add_event()
    pages = ["/", "/events/past", "/login", "/signup", "/does-not-exist"]
    for url in pages:
        assert b"Served by instance <code>local</code> in <code>local</code>" in client.get(url).data, url
    signup(client)
    for url in ["/", f"/events/{event.id}", "/my/registrations"]:
        assert b"Served by instance <code>local</code>" in client.get(url).data, url


def test_admin_sees_admin_links(client):
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")
    page = client.get("/").data
    for link in ADMIN_LINKS:
        assert link in page
    assert b">Admin</span>" in page


def test_student_does_not_see_admin_links(client):
    signup(client)
    page = client.get("/").data
    for link in ADMIN_LINKS:
        assert link not in page
    assert b">Student</span>" in page and b"My registrations" in page


def test_visitor_sees_log_in_and_sign_up(client):
    page = client.get("/").data
    assert b'href="/login"' in page and b'href="/signup"' in page
    for link in ADMIN_LINKS:
        assert link not in page


def test_menu_button_is_accessible(client):
    page = client.get("/").data
    assert b'class="nav-toggle" aria-expanded="false" aria-controls="site-nav"' in page
    assert b'id="site-nav"' in page


def test_no_cdn_stylesheet(client):
    page = client.get("/").data
    assert b"pico" not in page.lower() and b"/static/css/site.css" in page
