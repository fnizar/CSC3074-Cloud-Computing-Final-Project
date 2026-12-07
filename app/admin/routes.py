"""Admin-only pages: the dashboard and QR check-in at the door."""
from datetime import datetime

from flask import render_template, request
from sqlalchemy import case, func, select

from ..auth.decorators import admin_required
from ..extensions import db
from ..likes import like_count_subquery
from ..models import Event, Registration
from ..registrations.service import CheckIn, check_in
from ..tickets import read_ticket_code
from . import bp


def _is(status):
    """1 for rows with this status, else 0 – summed to count them in one query."""
    return case((Registration.status == status, 1), else_=0)


@bp.get("/admin")
@admin_required
def dashboard():
    now = datetime.now()

    # Totals, each worked out by the database with COUNT / SUM / AVG (no rows loaded).
    upcoming_count, avg_fill = db.session.execute(
        select(func.count(Event.id), func.avg(Event.seats_taken * 100.0 / Event.capacity))
        .where(Event.starts_at >= now)
    ).one()
    total_registrations, total_checkins = db.session.execute(
        select(
            func.coalesce(func.sum(_is("registered") + _is("checked_in")), 0),
            func.coalesce(func.sum(_is("checked_in")), 0),
        )
    ).one()

    # Per-event check-in counts in one grouped query, joined to the upcoming events.
    checkins = (
        select(Registration.event_id, func.sum(_is("checked_in")).label("checked_in"))
        .group_by(Registration.event_id)
        .subquery()
    )
    likes = like_count_subquery()
    rows = db.session.execute(
        select(Event, func.coalesce(checkins.c.checked_in, 0), func.coalesce(likes.c.likes, 0))
        .outerjoin(checkins, checkins.c.event_id == Event.id)
        .outerjoin(likes, likes.c.event_id == Event.id)
        .where(Event.starts_at >= now)
        .order_by(Event.starts_at)
    ).all()

    totals = {
        "upcoming": upcoming_count,
        "registrations": int(total_registrations),
        "checkins": int(total_checkins),
        "avg_fill": round(float(avg_fill)) if avg_fill is not None else 0,
    }
    return render_template("admin/dashboard.html", totals=totals, rows=rows)


@bp.route("/admin/checkin", methods=["GET", "POST"])
@admin_required
def checkin():
    result = None
    if request.method == "POST":
        result = _check_code(request.form.get("code", ""))
    return render_template("admin/checkin.html", result=result)


def _check_code(raw):
    code = raw.strip()
    try:
        # Verifies the signature: a forged or edited code raises an error here.
        registration_id = int(read_ticket_code(code))
    except Exception:
        return {"kind": "invalid"}
    outcome, registration = check_in(registration_id)
    if outcome is CheckIn.NOT_FOUND:
        return {"kind": "invalid"}
    return {"kind": outcome.value, "registration": registration,
            "student": registration.user, "event": registration.event}
