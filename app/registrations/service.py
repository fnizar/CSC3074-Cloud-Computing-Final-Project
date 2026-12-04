"""Registering and cancelling, written so an event can never be overbooked.

Many EC2 instances may handle registrations for the same event at the same moment,
so the check ("is there a place left?") and the change ("take the place") must
happen as one step inside the database. Checking in Python first and writing
afterwards leaves a gap in which another instance can take the same place.

REGISTRATION_MODE = "naive" switches to that unsafe check-then-write version. It
exists only for the concurrency experiment (test T7) and must never be used live.
"""
from datetime import datetime
from enum import Enum

from flask import current_app
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Event, Registration


class Result(str, Enum):
    REGISTERED = "registered"
    FULL = "full"
    ALREADY = "already"
    CLOSED = "closed"
    NOT_FOUND = "not_found"
    CANCELLED = "cancelled"
    NOT_REGISTERED = "not_registered"


def register(event_id, user_id):
    if current_app.config.get("REGISTRATION_MODE") == "naive":
        return _register_naive(event_id, user_id)
    return _register_safe(event_id, user_id)


def _register_safe(event_id, user_id):
    try:
        # 1. Take a place only if one is free. The WHERE condition is checked by the
        #    database while it holds a lock on this event's row, so two requests can
        #    never both take the last place: the second waits, re-checks and gets 0 rows.
        taken = db.session.execute(
            update(Event)
            .where(
                Event.id == event_id,
                Event.seats_taken < Event.capacity,
                Event.starts_at >= datetime.now(),
            )
            .values(seats_taken=Event.seats_taken + 1)
        ).rowcount
        if taken != 1:
            db.session.rollback()
            return _why_not_open(event_id)

        # 2. Record the registration. Lock any earlier row for this student, so a
        #    cancelled registration is reused rather than duplicated.
        existing = db.session.scalar(
            select(Registration)
            .where(Registration.event_id == event_id, Registration.user_id == user_id)
            .with_for_update()
        )
        if existing is not None and existing.status != "cancelled":
            db.session.rollback()  # also gives back the place taken in step 1
            return Result.ALREADY
        if existing is not None:
            existing.status = "registered"
            existing.ticket_key = None
        else:
            db.session.add(Registration(event_id=event_id, user_id=user_id))

        db.session.commit()
        return Result.REGISTERED
    except IntegrityError:
        # Two requests from the same student raced; the unique (event_id, user_id)
        # rule rejected the second one.
        db.session.rollback()
        return Result.ALREADY


def _register_naive(event_id, user_id):
    """UNSAFE on purpose: read, decide in Python, then write."""
    event = db.session.get(Event, event_id)
    if event is None:
        return Result.NOT_FOUND
    count = db.session.scalar(
        select(func.count()).select_from(Registration).where(
            Registration.event_id == event_id, Registration.status == "registered"
        )
    )
    if count >= event.capacity:
        return Result.FULL
    try:
        db.session.add(Registration(event_id=event_id, user_id=user_id))
        event.seats_taken = count + 1
        db.session.commit()
        return Result.REGISTERED
    except IntegrityError:
        db.session.rollback()
        return Result.ALREADY


def cancel(event_id, user_id):
    registration = db.session.scalar(
        select(Registration)
        .where(
            Registration.event_id == event_id,
            Registration.user_id == user_id,
            Registration.status == "registered",
        )
        .with_for_update()
    )
    if registration is None:
        db.session.rollback()
        return Result.NOT_REGISTERED
    registration.status = "cancelled"
    db.session.execute(
        update(Event)
        .where(Event.id == event_id, Event.seats_taken > 0)
        .values(seats_taken=Event.seats_taken - 1)
    )
    db.session.commit()
    return Result.CANCELLED


class CheckIn(str, Enum):
    CHECKED_IN = "checked_in"
    ALREADY = "already"
    CANCELLED = "cancelled"
    NOT_FOUND = "not_found"


def check_in(registration_id):
    """Mark a registration as checked in at the door. Returns (CheckIn, registration).

    The row is locked (SELECT ... FOR UPDATE) so if two scanners read the same ticket
    at once, the second waits, then sees "checked_in" and reports ALREADY.
    seats_taken is not changed: a checked-in student still holds their place.
    """
    registration = db.session.scalar(
        select(Registration).where(Registration.id == registration_id).with_for_update()
    )
    if registration is None:
        db.session.rollback()
        return CheckIn.NOT_FOUND, None
    if registration.status == "cancelled":
        db.session.rollback()
        return CheckIn.CANCELLED, registration
    if registration.status == "checked_in":
        db.session.rollback()
        return CheckIn.ALREADY, registration
    registration.status = "checked_in"
    db.session.commit()
    return CheckIn.CHECKED_IN, registration


def _why_not_open(event_id):
    event = db.session.get(Event, event_id)
    if event is None:
        return Result.NOT_FOUND
    if event.starts_at < datetime.now():
        return Result.CLOSED
    return Result.FULL


def status_for(event_id, user_id):
    """The student's current status for one event, or None."""
    return db.session.scalar(
        select(Registration.status).where(
            Registration.event_id == event_id, Registration.user_id == user_id
        )
    )
