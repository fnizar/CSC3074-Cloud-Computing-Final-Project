import io

import boto3
import pytest
from moto import mock_aws
from PIL import Image
from sqlalchemy import select

from app.extensions import db
from app.models import Event
from test_events import event_data, login_admin

BUCKET = "cer-test-bucket"


def png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "blue").save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture()
def s3(app):
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        app.config["S3_BUCKET"] = BUCKET
        yield client


def keys(s3):
    return [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])]


def test_poster_is_uploaded_to_s3_and_served_by_presigned_link(client, s3):
    login_admin(client)
    data = event_data(poster=(io.BytesIO(png_bytes()), "poster.png"))
    client.post("/admin/events/new", data=data, content_type="multipart/form-data")
    event = db.session.scalar(select(Event))
    assert event.poster_key.startswith(f"posters/{event.id}/") and event.poster_key.endswith(".png")
    assert keys(s3) == [event.poster_key]
    head = s3.head_object(Bucket=BUCKET, Key=event.poster_key)
    assert head["ContentType"] == "image/png"
    page = client.get(f"/events/{event.id}").data.decode()
    assert "X-Amz-Signature" in page and "X-Amz-Expires=300" in page


def test_non_image_file_is_rejected(client, s3):
    login_admin(client)
    data = event_data(poster=(io.BytesIO(b"not really an image"), "poster.png"))
    response = client.post("/admin/events/new", data=data, content_type="multipart/form-data")
    assert b"not a valid image" in response.data
    assert db.session.scalar(select(Event)) is None
    assert keys(s3) == []


def test_wrong_file_type_is_rejected(client, s3):
    login_admin(client)
    data = event_data(poster=(io.BytesIO(b"%PDF-1.4"), "poster.pdf"))
    response = client.post("/admin/events/new", data=data, content_type="multipart/form-data")
    assert b"Images only" in response.data


def test_replacing_and_deleting_poster_cleans_up_s3(client, s3):
    login_admin(client)
    client.post("/admin/events/new", data=event_data(poster=(io.BytesIO(png_bytes()), "a.png")),
                content_type="multipart/form-data")
    event = db.session.scalar(select(Event))
    first_key = event.poster_key
    client.post(f"/admin/events/{event.id}/edit",
                data=event_data(poster=(io.BytesIO(png_bytes()), "b.png")),
                content_type="multipart/form-data")
    second_key = db.session.get(Event, event.id).poster_key
    assert second_key != first_key and keys(s3) == [second_key]
    client.post(f"/admin/events/{event.id}/delete")
    assert keys(s3) == []


def test_local_storage_when_no_bucket(client, app):
    login_admin(client)
    client.post("/admin/events/new", data=event_data(poster=(io.BytesIO(png_bytes()), "p.png")),
                content_type="multipart/form-data")
    event = db.session.scalar(select(Event))
    response = client.get(f"/files/{event.poster_key}")
    assert response.status_code == 200 and response.data == png_bytes()
    assert client.get("/files/../../etc/passwd").status_code == 404
