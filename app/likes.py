"""'Interested' likes: toggle one, and count them for a page of events.

The UNIQUE (event_id, user_id) constraint is what stops duplicates: if two like requests
from the same student race each other, the second INSERT fails with IntegrityError and
is treated as "already liked" instead of an error.
"""
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import EventLike


def toggle_like(event_id, user_id):
    """Like the event, or remove the like if there is one. Returns (liked, count)."""
    removed = db.session.execute(
        delete(EventLike).where(EventLike.event_id == event_id, EventLike.user_id == user_id)
    ).rowcount
    if removed:
        db.session.commit()
        liked = False
    else:
        db.session.add(EventLike(event_id=event_id, user_id=user_id))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()  # another request liked it a moment ago: same result
        liked = True
    return liked, like_count(event_id)


def like_count(event_id):
    return db.session.scalar(
        select(func.count(EventLike.id)).where(EventLike.event_id == event_id)
    )


def likes_for(events, user=None):
    """{'counts': {event_id: n}, 'mine': {event_ids the user liked}} in two small queries."""
    ids = [e.id for e in events]
    if not ids:
        return {"counts": {}, "mine": set()}
    counts = dict(db.session.execute(
        select(EventLike.event_id, func.count(EventLike.id))
        .where(EventLike.event_id.in_(ids)).group_by(EventLike.event_id)
    ).all())
    mine = set()
    if user is not None and user.is_authenticated:
        mine = set(db.session.scalars(
            select(EventLike.event_id).where(EventLike.event_id.in_(ids), EventLike.user_id == user.id)
        ))
    return {"counts": counts, "mine": mine}


def like_count_subquery():
    """(event_id, likes) rows, for sorting by popularity and the admin dashboard."""
    return (
        select(EventLike.event_id, func.count(EventLike.id).label("likes"))
        .group_by(EventLike.event_id)
        .subquery()
    )
