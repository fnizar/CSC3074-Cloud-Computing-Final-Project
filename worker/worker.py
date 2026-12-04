"""Ticket worker: reads jobs from SQS and makes QR tickets.

Run on the worker instances with:  python -m worker.worker

A message is deleted only after its ticket is saved. If the worker crashes or the
job fails, SQS makes the message visible again after the visibility timeout (60 s)
and another worker retries it. After 3 failed attempts SQS moves it to the
dead-letter queue, where an alarm tells the team.
"""
import json
import logging
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.tickets import _sqs, make_ticket  # noqa: E402

log = logging.getLogger("worker")
running = True


def _stop(*_):
    global running
    running = False
    log.info("Stop requested; finishing current batch")


def process_batch(app, wait_seconds=20):
    """Receive up to 10 messages and process them. Returns how many succeeded."""
    queue_url = app.config["SQS_QUEUE_URL"]
    response = _sqs().receive_message(
        QueueUrl=queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=wait_seconds
    )
    done = 0
    for message in response.get("Messages", []):
        try:
            registration_id = int(json.loads(message["Body"])["registration_id"])
            outcome = make_ticket(registration_id)
            _sqs().delete_message(QueueUrl=queue_url, ReceiptHandle=message["ReceiptHandle"])
            log.info("Ticket for registration %s: %s", registration_id, outcome)
            done += 1
        except Exception:
            db.session.rollback()
            log.exception("Ticket job failed; SQS will retry it: %s", message.get("Body"))
        finally:
            db.session.remove()
    return done


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = create_app()
    if not app.config.get("SQS_QUEUE_URL"):
        sys.exit("SQS_QUEUE_URL is not set; nothing to do.")
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    log.info("Worker started on %s", app.config["INSTANCE_ID"])
    with app.app_context():
        while running:
            try:
                process_batch(app)
            except Exception:
                log.exception("Could not read from SQS; retrying")
    log.info("Worker stopped")


if __name__ == "__main__":
    main()
