"""Event pages: anyone logged in can browse; only admins can create, edit or delete."""
from datetime import datetime

from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from ..auth.decorators import admin_required
from .. import storage
from ..extensions import db
from ..models import Event, Registration
from ..registrations.service import status_for
from . import bp
from .forms import EventForm


@bp.get("/")
def list_events():
    upcoming = db.session.scalars(
        select(Event).where(Event.starts_at >= datetime.now()).order_by(Event.starts_at)
    ).all()
    return render_template("events/list.html", events=upcoming, my_statuses=_my_statuses())


def _my_statuses():
    """{event_id: status} for the logged-in student's active registrations (one query)."""
    if not current_user.is_authenticated:
        return {}
    rows = db.session.execute(
        select(Registration.event_id, Registration.status).where(
            Registration.user_id == current_user.id, Registration.status != "cancelled"
        )
    ).all()
    return dict(rows)


@bp.get("/events/<int:event_id>")
@login_required
def detail(event_id):
    event = db.get_or_404(Event, event_id)
    my_status = status_for(event_id, current_user.id)
    return render_template("events/detail.html", event=event, my_status=my_status)


@bp.route("/admin/events/new", methods=["GET", "POST"])
@admin_required
def create():
    form = EventForm()
    if form.validate_on_submit():
        event = Event(created_by=current_user.id)
        _fill(event, form)
        db.session.add(event)
        db.session.flush()  # gives the event its id, used in the poster's S3 key
        _store_poster(event, form)
        db.session.commit()
        flash("Event created.", "success")
        return redirect(url_for("events.detail", event_id=event.id))
    return render_template("events/form.html", form=form, heading="Create event")


@bp.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(event_id):
    event = db.get_or_404(Event, event_id)
    form = EventForm(obj=event, seats_taken=event.seats_taken)
    if form.validate_on_submit():
        _fill(event, form)
        _store_poster(event, form)
        db.session.commit()
        flash("Event updated.", "success")
        return redirect(url_for("events.detail", event_id=event.id))
    return render_template("events/form.html", form=form, heading="Edit event", event=event)


@bp.post("/admin/events/<int:event_id>/delete")
@admin_required
def delete(event_id):
    event = db.get_or_404(Event, event_id)
    poster_key = event.poster_key
    db.session.delete(event)
    db.session.commit()
    storage.delete(poster_key)
    flash(f"Deleted “{event.title}” and its registrations.", "info")
    return redirect(url_for("events.list_events"))


def _fill(event, form):
    event.title = form.title.data.strip()
    event.description = (form.description.data or "").strip() or None
    event.venue = form.venue.data.strip()
    event.starts_at = form.starts_at.data
    event.capacity = form.capacity.data


def _store_poster(event, form):
    file = form.poster.data
    if not file or not getattr(file, "filename", ""):
        return
    old_key = event.poster_key
    key = storage.poster_key(event.id, file.filename)
    ext = key.rsplit(".", 1)[-1]
    storage.save(key, file.read(), storage.ALLOWED_IMAGE_TYPES[ext])
    event.poster_key = key
    if old_key:
        storage.delete(old_key)
