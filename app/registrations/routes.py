import csv
import io
from datetime import datetime

from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from .. import storage
from ..tickets import request_ticket
from ..auth.decorators import admin_required
from ..extensions import db
from ..models import Event, Registration, User
from . import bp
from .service import Result, cancel, register

MESSAGES = {
    Result.REGISTERED: ("You are registered. See you there!", "success"),
    Result.FULL: ("Sorry, this event is full.", "error"),
    Result.ALREADY: ("You are already registered for this event.", "info"),
    Result.CLOSED: ("Registration has closed for this event.", "error"),
    Result.CANCELLED: ("Your registration has been cancelled.", "info"),
    Result.NOT_REGISTERED: ("You are not registered for this event.", "error"),
}


@bp.post("/events/<int:event_id>/register")
@login_required
def register_view(event_id):
    result = register(event_id, current_user.id)
    if result is Result.NOT_FOUND:
        abort(404)
    if result is Result.REGISTERED:
        # Only after the registration has committed, so a rolled-back one never gets a ticket.
        registration_id = db.session.scalar(select(Registration.id).where(
            Registration.event_id == event_id, Registration.user_id == current_user.id))
        request_ticket(registration_id)
    flash(*MESSAGES[result])
    return redirect(url_for("events.detail", event_id=event_id))


@bp.post("/events/<int:event_id>/cancel")
@login_required
def cancel_view(event_id):
    flash(*MESSAGES[cancel(event_id, current_user.id)])
    return redirect(url_for("events.detail", event_id=event_id))


@bp.post("/my/registrations/<int:registration_id>/ticket")
@login_required
def resend_ticket(registration_id):
    registration = db.get_or_404(Registration, registration_id)
    if registration.user_id != current_user.id or registration.status == "cancelled":
        abort(403)
    if request_ticket(registration.id):
        flash("Your ticket is being prepared. Refresh in a few seconds.", "info")
    else:
        flash("Could not request the ticket right now. Please try again.", "error")
    return redirect(url_for("registrations.mine"))


@bp.get("/my/registrations")
@login_required
def mine():
    rows = db.session.execute(
        select(Registration, Event)
        .join(Event, Registration.event_id == Event.id)
        .where(Registration.user_id == current_user.id, Registration.status != "cancelled")
        .order_by(Event.starts_at)
    ).all()
    return render_template("registrations/mine.html", rows=rows)


def _attendees(event_id):
    return db.session.execute(
        select(Registration, User)
        .join(User, Registration.user_id == User.id)
        .where(Registration.event_id == event_id)
        .order_by(Registration.created_at)
    ).all()


@bp.get("/admin/events/<int:event_id>/attendees")
@admin_required
def attendees(event_id):
    event = db.get_or_404(Event, event_id)
    rows = _attendees(event_id)
    counts = {"registered": 0, "checked_in": 0, "cancelled": 0}
    for registration, _ in rows:
        counts[registration.status] += 1
    # "Active" = still holding a place (registered or already checked in).
    active = counts["registered"] + counts["checked_in"]
    return render_template("registrations/attendees.html", event=event, rows=rows,
                           active=active, counts=counts)


def _safe_cell(value):
    """Stop spreadsheet formula injection: a cell starting with = + - @ is run as a
    formula by Excel, so prefix it with an apostrophe to keep it as plain text."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@bp.post("/admin/events/<int:event_id>/export")
@admin_required
def export_csv(event_id):
    event = db.get_or_404(Event, event_id)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Name", "Email", "Status", "Registered at"])
    for registration, user in _attendees(event_id):
        writer.writerow([_safe_cell(user.name), _safe_cell(user.email), registration.status,
                         registration.created_at.strftime("%Y-%m-%d %H:%M")])
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    key = f"exports/{event_id}/{stamp}.csv"
    storage.save(key, buffer.getvalue().encode("utf-8-sig"), "text/csv")
    return redirect(storage.url_for_key(key, download_name=f"attendees-event-{event_id}-{stamp}.csv"))
