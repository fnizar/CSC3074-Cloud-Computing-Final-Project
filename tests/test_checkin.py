"""D5 QR check-in."""
from app.extensions import db
from app.models import Event, Registration, User
from app.registrations.service import Result, cancel, register
from app.tickets import ticket_code
from conftest import login, make_admin, signup
from helpers import add_event


def setup_ticket(capacity=5):
    event = add_event("Cloud Night", capacity=capacity)
    amy = User(name="Amy Tan", email="amy@example.com", password_hash="x")
    db.session.add(amy)
    db.session.commit()
    assert register(event.id, amy.id) is Result.REGISTERED
    registration = db.session.scalar(db.select(Registration).where(Registration.user_id == amy.id))
    return event, amy, registration


def as_admin(client):
    make_admin()
    login(client, email="admin@example.com", password="adminpass123")


def scan(client, code):
    return client.post("/admin/checkin", data={"code": code}).get_data(as_text=True)


def test_valid_ticket_is_checked_in(client):
    event, amy, registration = setup_ticket()
    as_admin(client)
    page = scan(client, ticket_code(registration.id))
    assert "Checked in" in page and "Amy Tan" in page and "Cloud Night" in page
    assert db.session.get(Registration, registration.id).status == "checked_in"


def test_checking_in_does_not_change_seats_taken(client):
    event, amy, registration = setup_ticket()
    assert db.session.get(Event, event.id).seats_taken == 1
    as_admin(client)
    scan(client, ticket_code(registration.id))
    assert db.session.get(Event, event.id).seats_taken == 1


def test_second_scan_says_already_checked_in(client):
    event, amy, registration = setup_ticket()
    as_admin(client)
    scan(client, ticket_code(registration.id))
    page = scan(client, "  " + ticket_code(registration.id) + "\n")  # scanners may add spaces/newlines
    assert "Already checked in" in page and "Amy Tan" in page
    assert db.session.get(Registration, registration.id).status == "checked_in"
    assert db.session.get(Event, event.id).seats_taken == 1


def test_forged_code_is_rejected(client):
    event, amy, registration = setup_ticket()
    as_admin(client)
    good = ticket_code(registration.id)
    for bad in ["CER-TICKET:eyJyIjoxfQ.forged", good[:-2] + "xx", "hello", "", "CER-TICKET:"]:
        assert "This is not a valid ticket" in scan(client, bad)
    assert db.session.get(Registration, registration.id).status == "registered"


def test_code_signed_with_another_key_is_rejected(client, app):
    event, amy, registration = setup_ticket()
    as_admin(client)
    real_key = app.config["SECRET_KEY"]
    app.config["SECRET_KEY"] = "attacker-key"
    forged = ticket_code(registration.id)
    app.config["SECRET_KEY"] = real_key
    assert "This is not a valid ticket" in scan(client, forged)


def test_valid_signature_for_missing_registration_is_rejected(client):
    setup_ticket()
    as_admin(client)
    assert "This is not a valid ticket" in scan(client, ticket_code(9999))


def test_cancelled_registration_is_rejected(client):
    event, amy, registration = setup_ticket()
    cancel(event.id, amy.id)
    as_admin(client)
    page = scan(client, ticket_code(registration.id))
    assert "Registration cancelled" in page
    assert db.session.get(Registration, registration.id).status == "cancelled"


def test_cannot_cancel_after_check_in(client):
    event, amy, registration = setup_ticket()
    as_admin(client)
    scan(client, ticket_code(registration.id))
    assert cancel(event.id, amy.id) is Result.NOT_REGISTERED
    assert db.session.get(Event, event.id).seats_taken == 1


def test_student_gets_403(client):
    event, amy, registration = setup_ticket()
    signup(client)
    assert client.get("/admin/checkin").status_code == 403
    assert client.post("/admin/checkin", data={"code": ticket_code(registration.id)}).status_code == 403
    assert db.session.get(Registration, registration.id).status == "registered"


def test_checked_in_shows_on_attendees_and_my_registrations(client):
    event, amy, registration = setup_ticket()
    as_admin(client)
    scan(client, ticket_code(registration.id))
    page = client.get(f"/admin/events/{event.id}/attendees").get_data(as_text=True)
    assert 'stat__value">1</span><span class="stat__label">Checked in' in page
    client.post("/logout")
    signup(client, email="amy2@example.com")  # a different student sees nothing of Amy's
    student = db.session.scalar(db.select(User).where(User.email == "amy2@example.com"))
    register(event.id, student.id)
    reg2 = db.session.scalar(db.select(Registration).where(Registration.user_id == student.id))
    reg2.status = "checked_in"
    db.session.commit()
    assert "Checked in" in client.get("/my/registrations").get_data(as_text=True)
