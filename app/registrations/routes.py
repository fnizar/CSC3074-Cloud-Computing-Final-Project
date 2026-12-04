from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from ..extensions import db
from ..models import Event, Registration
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
    flash(*MESSAGES[result])
    return redirect(url_for("events.detail", event_id=event_id))


@bp.post("/events/<int:event_id>/cancel")
@login_required
def cancel_view(event_id):
    flash(*MESSAGES[cancel(event_id, current_user.id)])
    return redirect(url_for("events.detail", event_id=event_id))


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
