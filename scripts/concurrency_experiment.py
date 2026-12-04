"""Concurrency experiment for the deep dive (test T7).

Creates one event with a small capacity and many test students, then fires all
their registrations at the same moment from parallel threads, each with its own
database connection (like requests arriving on different EC2 instances).

Run it against the local MySQL database:
    python scripts/concurrency_experiment.py --mode safe
    python scripts/concurrency_experiment.py --mode naive

It prints how many registrations were accepted compared with the capacity.
The test data is deleted afterwards.
"""
import argparse
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import delete, func, select  # noqa: E402

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Event, Registration, User  # noqa: E402
from app.registrations.service import Result, register  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["safe", "naive"], default="safe")
    parser.add_argument("--capacity", type=int, default=10)
    parser.add_argument("--students", type=int, default=50)
    args = parser.parse_args()

    class ExperimentConfig(Config):
        REGISTRATION_MODE = args.mode
        SQLALCHEMY_ENGINE_OPTIONS = {"pool_size": args.students + 5, "max_overflow": 0}

    app = create_app(ExperimentConfig)
    tag = f"concurrency-{int(time.time())}"

    with app.app_context():
        admin = User(name="Experiment", email=f"{tag}-admin@example.com", role="admin", password_hash="x")
        db.session.add(admin)
        db.session.flush()
        event = Event(title=tag, venue="Lab", capacity=args.capacity, created_by=admin.id,
                      starts_at=datetime.now() + timedelta(days=1))
        students = [User(name=f"S{i}", email=f"{tag}-{i}@example.com", password_hash="x")
                    for i in range(args.students)]
        db.session.add(event)
        db.session.add_all(students)
        db.session.commit()
        event_id, student_ids = event.id, [s.id for s in students]

    start_gate = threading.Barrier(args.students)

    def attempt(student_id):
        with app.app_context():
            start_gate.wait()  # release every thread at the same instant
            try:
                return register(event_id, student_id)
            finally:
                db.session.remove()

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.students) as pool:
        results = list(pool.map(attempt, student_ids))
    elapsed = time.perf_counter() - started

    with app.app_context():
        rows = db.session.scalar(select(func.count()).select_from(Registration).where(
            Registration.event_id == event_id, Registration.status == "registered"))
        seats_taken = db.session.get(Event, event_id).seats_taken
        accepted = sum(r is Result.REGISTERED for r in results)

        print(f"Mode:                      {args.mode}")
        print(f"Capacity:                  {args.capacity}")
        print(f"Simultaneous attempts:     {args.students}")
        print(f"Accepted registrations:    {accepted}")
        print(f"Registration rows in DB:   {rows}")
        print(f"seats_taken counter:       {seats_taken}")
        print(f"Time taken:                {elapsed:.2f} s")
        if rows > args.capacity:
            verdict = "OVERBOOKED"
        elif seats_taken != rows:
            verdict = "COUNTER WRONG"
        else:
            verdict = "CORRECT - never over capacity"
        print("RESULT:", verdict)

        db.session.execute(delete(Registration).where(Registration.event_id == event_id))
        db.session.execute(delete(Event).where(Event.id == event_id))
        db.session.execute(delete(User).where(User.email.like(f"{tag}-%")))
        db.session.commit()


if __name__ == "__main__":
    main()
