"""QR tickets.

After a registration commits, the web instance puts a small job on the SQS queue
and answers the student straight away. A separate worker instance picks the job up,
draws the QR code, saves it to S3 and records the ticket key. Generating images in
the background keeps registration fast during a rush, and the queue keeps the job
safe if a worker crashes (SQS hands it to another worker).

Without SQS_QUEUE_URL (on a laptop) the ticket is made straight away instead.
"""
import io
import json

import boto3
import qrcode
from flask import current_app
from itsdangerous import URLSafeSerializer

from . import storage
from .extensions import db
from .models import Registration


def _sqs():
    return boto3.client("sqs", region_name=current_app.config["AWS_REGION"])


def ticket_code(registration_id):
    """Signed ticket ID: it cannot be forged without the app's secret key."""
    signer = URLSafeSerializer(current_app.config["SECRET_KEY"], salt="ticket")
    return "CER-TICKET:" + signer.dumps({"r": registration_id})


def read_ticket_code(code):
    signer = URLSafeSerializer(current_app.config["SECRET_KEY"], salt="ticket")
    return signer.loads(code.removeprefix("CER-TICKET:"))["r"]


def request_ticket(registration_id):
    """Ask for a ticket. Returns True if the request was accepted."""
    queue_url = current_app.config.get("SQS_QUEUE_URL")
    if not queue_url:
        make_ticket(registration_id)
        return True
    try:
        _sqs().send_message(QueueUrl=queue_url, MessageBody=json.dumps({"registration_id": registration_id}))
        return True
    except Exception:
        # The registration itself is already saved; the student can press "resend ticket".
        current_app.logger.exception("Could not queue ticket for registration %s", registration_id)
        return False


def make_ticket(registration_id):
    """Create and store the QR ticket. Safe to run twice for the same registration."""
    registration = db.session.get(Registration, registration_id)
    if registration is None or registration.status == "cancelled":
        return "skipped"
    image = qrcode.make(ticket_code(registration_id), box_size=8, border=2)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    key = f"tickets/{registration_id}.png"
    storage.save(key, buffer.getvalue(), "image/png")
    registration.ticket_key = key
    db.session.commit()
    return "created"
