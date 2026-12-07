"""Event pages: anyone logged in can browse; only admins can create, edit or delete."""
from datetime import datetime, time, timedelta

from flask import (
    abort,
    current_app,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import func, or_, select

from ..auth.decorators import admin_required
from .. import storage
from ..auth.routes import _safe_next
from ..campus import get_building, get_campus
from ..likes import like_count_subquery, likes_for, toggle_like
from ..ical import event_ics
from ..extensions import db
from ..models import Event, Registration
from ..registrations.service import status_for
from . import bp
from .forms import EventForm
from .links import SOCIAL_SITES

ORGANISER_FIELDS = ("organiser_name", "contact_email", "contact_phone", *SOCIAL_SITES)


@bp.get("/")
def list_events():
    filters = _read_filters(request.args)
    query = select(Event).where(Event.starts_at >= datetime.now())
    query = _apply_filters(query, filters)
    if filters["sort"] == "popular":
        # Most liked first (events with no likes count as 0), then the soonest.
        likes = like_count_subquery()
        query = query.outerjoin(likes, likes.c.event_id == Event.id).order_by(
            func.coalesce(likes.c.likes, 0).desc(), Event.starts_at)
    else:
        query = query.order_by(Event.starts_at)
    upcoming = db.session.scalars(query).all()
    return render_template("events/list.html", events=upcoming, my_statuses=_my_statuses(),
                           filters=filters, filtering=_is_filtering(filters),
                           likes=likes_for(upcoming, current_user),
                           campus_label=get_campus()["short_name"])


@bp.get("/events/past")
def past_events():
    """Read-only archive of events that have already started, newest first."""
    past = db.session.scalars(
        select(Event).where(Event.starts_at < datetime.now()).order_by(Event.starts_at.desc())
    ).all()
    return render_template("events/past.html", events=past, likes=likes_for(past, current_user))


@bp.get("/map")
def campus_map():
    """The whole campus plan. ?building=A lists that building's upcoming events (no JavaScript)."""
    campus = get_campus()
    upcoming = db.session.scalars(
        select(Event).where(Event.starts_at >= datetime.now()).order_by(Event.starts_at)
    ).all()
    counts = {}
    for event in upcoming:
        if event.building_id:
            counts[event.building_id] = counts.get(event.building_id, 0) + 1

    building = get_building(request.args.get("building", "").strip())
    events = [e for e in upcoming if building and e.building_id == building["id"]]
    return render_template("events/map.html", campus=campus, building=building,
                           events=events, counts=counts, my_statuses=_my_statuses(),
                           likes=likes_for(events, current_user))


def _parse_date(value):
    """'2026-12-31' → date, or None for empty or invalid input (ignored, not an error)."""
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def _read_filters(args):
    return {
        "q": (args.get("q") or "").strip()[:100],
        "date_from": _parse_date(args.get("from")),
        "date_to": _parse_date(args.get("to")),
        "available": args.get("available") == "1",
        "sort": "popular" if args.get("sort") == "popular" else "date",
    }


def _is_filtering(filters):
    return bool(filters["q"] or filters["date_from"] or filters["date_to"] or filters["available"]
                or filters["sort"] != "date")


def _apply_filters(query, filters):
    """Adds SQL WHERE conditions for the search form. All done by the database."""
    if filters["q"]:
        # Escape the LIKE wildcards so a search for "100%" means the text "100%".
        text = filters["q"].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{text}%"
        query = query.where(or_(
            Event.title.ilike(pattern, escape="\\"),
            Event.venue.ilike(pattern, escape="\\"),
            Event.description.ilike(pattern, escape="\\"),
        ))
    if filters["date_from"]:
        query = query.where(Event.starts_at >= datetime.combine(filters["date_from"], time.min))
    if filters["date_to"]:
        # "To 31 Dec" includes the whole of 31 Dec.
        query = query.where(Event.starts_at < datetime.combine(filters["date_to"] + timedelta(days=1), time.min))
    if filters["available"]:
        query = query.where(Event.seats_taken < Event.capacity)
    return query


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
def detail(event_id):
    """Event page. Public and read-only, so shared links and their previews work for
    everyone; registering, tickets, the calendar file and attendee lists still need a login."""
    event = db.get_or_404(Event, event_id)
    my_status = status_for(event_id, current_user.id) if current_user.is_authenticated else None
    return render_template("events/detail.html", event=event, my_status=my_status,
                           campus=get_campus(), building=get_building(event.building_id),
                           social_sites=SOCIAL_SITES, preview=_preview(event),
                           likes=likes_for([event], current_user))


@bp.post("/events/<int:event_id>/like")
@login_required
def like(event_id):
    """Toggle the "Interested" mark. Needs a login and the CSRF token (checked for every POST).
    Answers JSON to the page script, or redirects back for a plain form post (no JavaScript)."""
    event = db.get_or_404(Event, event_id)
    liked, count = toggle_like(event.id, current_user.id)
    if request.accept_mimetypes.best_match(["text/html", "application/json"]) == "application/json":
        return jsonify(liked=liked, count=count)
    flash("Marked as interested." if liked else "Removed from your interests.", "success")
    back = _safe_next(request.form.get("next"))
    if back == url_for("events.list_events") and not request.form.get("next"):
        back = url_for("events.detail", event_id=event.id)
    return redirect(back)


PREVIEW_TEXT_LENGTH = 160


def _preview(event):
    """Absolute links and text for the share menu and the Open Graph / Twitter card tags.
    Absolute URLs come from the request (ProxyFix on the servers), so no new setting is needed."""
    text = " ".join((event.description or "").split())
    if not text:
        text = f"{event.starts_at.strftime('%a %d %b %Y, %I:%M %p')} · {event.venue}"
    if len(text) > PREVIEW_TEXT_LENGTH:
        text = text[:PREVIEW_TEXT_LENGTH - 1].rstrip() + "…"
    return {
        "url": url_for("events.detail", event_id=event.id, _external=True),
        "title": event.title,
        "description": text,
        "image": url_for("events.poster_image", event_id=event.id, _external=True)
        if event.poster_key else None,
    }


@bp.get("/events/<int:event_id>/poster")
def poster_image(event_id):
    """A stable poster link for og:image. On S3 it redirects to a fresh 5-minute presigned
    link (so the preview never points at an expired one); on a laptop it serves the file."""
    event = db.get_or_404(Event, event_id)
    if not event.poster_key:
        abort(404)
    if current_app.config.get("S3_BUCKET"):
        response = redirect(storage.url_for_key(event.poster_key), 302)
        response.headers["Cache-Control"] = "public, max-age=60"
        return response
    return send_from_directory(storage.local_root(), event.poster_key)


@bp.get("/events/<int:event_id>/calendar.ics")
@login_required
def calendar_file(event_id):
    """Add-to-calendar file. Only for students registered for the event, or admins."""
    event = db.get_or_404(Event, event_id)
    if not current_user.is_admin and status_for(event_id, current_user.id) not in ("registered", "checked_in"):
        abort(403)
    body = event_ics(event)
    response = make_response(body)
    response.headers["Content-Type"] = "text/calendar; charset=utf-8"
    response.headers["Content-Disposition"] = f'attachment; filename="event-{event.id}.ics"'
    return response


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
    event.building_id = form.building_id.data or None
    event.room = (form.room.data or "").strip() or None
    event.directions = (form.directions.data or "").strip() or None
    for name in ORGANISER_FIELDS:
        setattr(event, name, (getattr(form, name).data or "").strip() or None)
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
