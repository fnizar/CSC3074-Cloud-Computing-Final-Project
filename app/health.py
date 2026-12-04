"""Health check used by the Application Load Balancer.

Returns 200 only when the database answers, so the load balancer stops sending
traffic to an instance that has lost its database connection.
"""
from flask import Blueprint
from sqlalchemy import text

from .extensions import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return {"status": "ok", "database": "reachable"}, 200
    except Exception:
        db.session.rollback()
        return {"status": "error", "database": "unreachable"}, 503
