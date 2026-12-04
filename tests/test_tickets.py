import json

import boto3
import pytest
from moto import mock_aws

from app.extensions import db
from app.models import Registration
from app.tickets import make_ticket, read_ticket_code, ticket_code
from conftest import signup
from test_posters import BUCKET, keys
from test_registrations import make_event
from worker.worker import process_batch


@pytest.fixture()
def aws(app):
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket=BUCKET)
        sqs = boto3.client("sqs", region_name="us-east-1")
        queue_url = sqs.create_queue(QueueName="cer-tickets")["QueueUrl"]
        app.config.update(S3_BUCKET=BUCKET, SQS_QUEUE_URL=queue_url)
        yield s3, sqs, queue_url


def run_worker(app):
    """Run one worker batch in its own app context, as a separate process would."""
    with app.app_context():
        return process_batch(app, wait_seconds=0)


def messages_waiting(sqs, queue_url):
    attrs = sqs.get_queue_attributes(QueueUrl=queue_url, AttributeNames=["ApproximateNumberOfMessages"])
    return int(attrs["Attributes"]["ApproximateNumberOfMessages"])


def test_registering_queues_a_ticket_job_and_worker_makes_it(client, app, aws):
    s3, sqs, queue_url = aws
    event = make_event()
    signup(client)
    client.post(f"/events/{event.id}/register")
    assert messages_waiting(sqs, queue_url) == 1
    registration = db.session.query(Registration).one()
    registration_id = registration.id
    assert registration.ticket_key is None
    assert b"Resend ticket" in client.get("/my/registrations").data

    assert run_worker(app) == 1
    db.session.expire_all()
    registration = db.session.get(Registration, registration_id)
    assert registration.ticket_key == f"tickets/{registration.id}.png"
    assert keys(s3) == [registration.ticket_key]
    assert messages_waiting(sqs, queue_url) == 0
    page = client.get("/my/registrations").data.decode()
    assert "X-Amz-Signature" in page and "Resend ticket" not in page


def test_worker_skips_cancelled_registrations(client, app, aws):
    s3, sqs, queue_url = aws
    event = make_event()
    signup(client)
    client.post(f"/events/{event.id}/register")
    client.post(f"/events/{event.id}/cancel")
    assert run_worker(app) == 1
    assert keys(s3) == []
    assert messages_waiting(sqs, queue_url) == 0


def test_failed_job_stays_on_queue_for_retry(client, app, aws):
    s3, sqs, queue_url = aws
    sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps({"registration_id": "not-a-number"}))
    assert run_worker(app) == 0
    sqs.set_queue_attributes(QueueUrl=queue_url, Attributes={"VisibilityTimeout": "0"})
    attrs = sqs.get_queue_attributes(QueueUrl=queue_url, AttributeNames=["ApproximateNumberOfMessagesNotVisible"])
    assert int(attrs["Attributes"]["ApproximateNumberOfMessagesNotVisible"]) + messages_waiting(sqs, queue_url) == 1


def test_without_sqs_ticket_is_made_straight_away(client, app):
    event = make_event()
    signup(client)
    client.post(f"/events/{event.id}/register")
    registration = db.session.query(Registration).one()
    assert registration.ticket_key == f"tickets/{registration.id}.png"
    assert client.get(f"/files/{registration.ticket_key}").status_code == 200


def test_ticket_code_is_signed(app):
    code = ticket_code(42)
    assert code.startswith("CER-TICKET:") and read_ticket_code(code) == 42
    import itsdangerous
    with pytest.raises(itsdangerous.BadSignature):
        read_ticket_code(code[:-3] + "abc")


def test_students_cannot_resend_other_peoples_tickets(client, app):
    event = make_event()
    signup(client)
    client.post(f"/events/{event.id}/register")
    client.post("/logout")
    signup(client, email="other@example.com")
    assert client.post("/my/registrations/1/ticket").status_code == 403


def test_make_ticket_twice_is_harmless(client, app):
    event = make_event()
    signup(client)
    client.post(f"/events/{event.id}/register")
    assert make_ticket(1) == "created" and make_ticket(1) == "created"
