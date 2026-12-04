import csv
import io

from app.extensions import db
from app.models import Registration, User
from conftest import signup
from test_events import event_data, login_admin
from test_posters import BUCKET, keys, s3  # noqa: F401  (s3 fixture)


def setup_event_with_attendee(client, name="Amy"):
    login_admin(client)
    client.post("/admin/events/new", data=event_data(capacity="5"))
    student = User(name=name, email="amy@example.com", password_hash="x")
    db.session.add(student)
    db.session.flush()
    db.session.add(Registration(event_id=1, user_id=student.id))
    db.session.commit()


def test_footer_shows_instance(client):
    page = client.get("/").data
    assert b"Served by instance <code>local</code>" in page


def test_admin_sees_attendee_list(client):
    setup_event_with_attendee(client)
    page = client.get("/admin/events/1/attendees").data
    assert b"Amy" in page and b"amy@example.com" in page and b"1 registered of 5 places" in page


def test_student_cannot_see_attendees(client):
    login_admin(client)
    client.post("/admin/events/new", data=event_data())
    client.post("/logout")
    signup(client, email="nosy@example.com")
    assert client.get("/admin/events/1/attendees").status_code == 403
    assert client.post("/admin/events/1/export").status_code == 403


def test_csv_export_goes_to_s3_with_presigned_download(client, s3):  # noqa: F811
    setup_event_with_attendee(client, name="=HYPERLINK(\"http://evil\")")
    response = client.post("/admin/events/1/export")
    assert response.status_code == 302
    location = response.headers["Location"]
    assert "X-Amz-Signature" in location and "attachment" in location
    (key,) = keys(s3)
    assert key.startswith("exports/1/") and key.endswith(".csv")
    body = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read().decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(body)))
    assert rows[0] == ["Name", "Email", "Status", "Registered at"]
    assert rows[1][0].startswith("'=")  # formula neutralised
