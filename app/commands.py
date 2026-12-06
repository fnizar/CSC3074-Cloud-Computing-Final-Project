"""Command-line tools, run with: flask --app app:create_app <command>."""
from datetime import datetime, time, timedelta

import click
from sqlalchemy import select, update
from werkzeug.security import generate_password_hash

from . import storage
from .extensions import db
from .models import Event, Registration, User

LOAD_TEST_EMAIL = "loadtest-{n}@example.com"
LOAD_TEST_EMAIL_LIKE = "loadtest-%@example.com"
LOAD_TEST_EVENT = "Load test event {n}"
LOAD_TEST_EVENT_LIKE = "Load test event %"


@click.command("create-admin")
@click.option("--name", prompt="Admin name")
@click.option("--email", prompt="Admin email")
@click.password_option("--password", prompt="Admin password")
def create_admin(name, email, password):
    """Create the first administrator account (or promote an existing user)."""
    email = email.strip().lower()
    user = db.session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(name=name.strip(), email=email)
        db.session.add(user)
    user.role = "admin"
    user.set_password(password)
    db.session.commit()
    click.echo(f"Admin account ready: {email}")


MIGRATION_LOCK = "cer_migrate"
MIGRATION_LOCK_TIMEOUT = 120  # seconds to wait for another instance to finish migrating


@click.command("safe-upgrade")
def safe_upgrade():
    """Bring the database schema up to date; safe when many servers start at once.

    Runs on every web server start (ExecStartPre in deploy/cer-web.service). On MySQL
    it first takes a named lock, so if several new instances start together only one
    migrates; the others wait, then find nothing left to do. Exits non-zero on any
    failure, which stops the web service from starting (the old servers keep serving).
    """
    from pathlib import Path

    from flask import current_app
    from flask_migrate import upgrade
    from sqlalchemy import text

    directory = str(Path(current_app.root_path).parent / "migrations")
    if db.engine.dialect.name != "mysql":
        # SQLite (tests, quick local runs) has a single writer anyway: no lock needed.
        upgrade(directory=directory)
        click.echo("Database schema is up to date.")
        return

    # A MySQL named lock belongs to the connection that took it, so keep this
    # connection open until the upgrade (which uses its own connection) is done.
    with db.engine.connect() as lock_conn:
        got = lock_conn.execute(text("SELECT GET_LOCK(:name, :timeout)"),
                                {"name": MIGRATION_LOCK, "timeout": MIGRATION_LOCK_TIMEOUT}).scalar()
        if got != 1:
            raise click.ClickException(
                f"Could not get the '{MIGRATION_LOCK}' lock within {MIGRATION_LOCK_TIMEOUT} s "
                "(another server may be stuck migrating).")
        click.echo(f"Got the '{MIGRATION_LOCK}' lock; upgrading the schema.")
        try:
            upgrade(directory=directory)
        finally:
            lock_conn.execute(text("SELECT RELEASE_LOCK(:name)"), {"name": MIGRATION_LOCK})
    click.echo("Database schema is up to date; lock released.")


@click.command("seed-load-test")
@click.option("--students", default=200, show_default=True, help="Number of load-test students.")
@click.option("--events", default=5, show_default=True, help="Number of future load-test events.")
@click.option("--capacity", default=1000, show_default=True, help="Places per load-test event.")
@click.option("--password", default="loadtest123", show_default=True, help="Shared password for every load-test student.")
def seed_load_test(students, events, capacity, password):
    """Create load-test students and events for Locust. Safe to run twice."""
    owner = db.session.scalar(select(User).where(User.role == "admin").order_by(User.id))
    if owner is None:
        raise click.ClickException("Create an admin first: flask create-admin")

    # Hash the shared password once (scrypt is slow on purpose) and reuse it.
    password_hash = generate_password_hash(password)
    existing = {u.email: u for u in db.session.scalars(
        select(User).where(User.email.like(LOAD_TEST_EMAIL_LIKE)))}
    created = 0
    for n in range(1, students + 1):
        email = LOAD_TEST_EMAIL.format(n=n)
        user = existing.get(email)
        if user is None:
            user = User(name=f"Load Test {n}", email=email, role="student")
            db.session.add(user)
            created += 1
        user.password_hash = password_hash

    event_created = 0
    for n in range(1, events + 1):
        title = LOAD_TEST_EVENT.format(n=n)
        event = db.session.scalar(select(Event).where(Event.title == title))
        if event is None:
            event = Event(
                title=title,
                venue=f"Load test hall {n}",
                description="Created by flask seed-load-test. Remove with flask clean-load-test.",
                starts_at=datetime.combine(datetime.now().date() + timedelta(days=7 + n), time(18, 0)),
                capacity=capacity,
                created_by=owner.id,
            )
            db.session.add(event)
            event_created += 1
        else:
            event.capacity = max(capacity, event.seats_taken)
    db.session.commit()
    click.echo(f"Load-test students: {students} ({created} new). Events: {events} ({event_created} new), "
               f"capacity {capacity}. Password: the --password value.")


@click.command("clean-load-test")
def clean_load_test():
    """Delete every load-test student, their registrations and the load-test events."""
    user_ids = list(db.session.scalars(select(User.id).where(User.email.like(LOAD_TEST_EMAIL_LIKE))))
    registrations = list(db.session.scalars(
        select(Registration).where(Registration.user_id.in_(user_ids)))) if user_ids else []

    # Give back any place a load-test student still holds on a real event.
    for registration in registrations:
        if registration.status != "cancelled":
            db.session.execute(
                update(Event)
                .where(Event.id == registration.event_id, Event.seats_taken > 0)
                .values(seats_taken=Event.seats_taken - 1)
            )
    ticket_keys = [r.ticket_key for r in registrations if r.ticket_key]
    for registration in registrations:
        db.session.delete(registration)

    events = list(db.session.scalars(select(Event).where(Event.title.like(LOAD_TEST_EVENT_LIKE))))
    for event in events:
        ticket_keys += [r.ticket_key for r in event.registrations if r.ticket_key]
        db.session.delete(event)  # also deletes its registrations
    db.session.flush()
    deleted_users = 0
    if user_ids:
        for user in db.session.scalars(select(User).where(User.id.in_(user_ids))):
            db.session.delete(user)
            deleted_users += 1
    db.session.commit()

    for key in set(ticket_keys):
        try:
            storage.delete(key)
        except Exception:  # a missing ticket file is fine
            pass
    click.echo(f"Removed {deleted_users} load-test students, {len(registrations)} of their registrations "
               f"and {len(events)} load-test events.")
