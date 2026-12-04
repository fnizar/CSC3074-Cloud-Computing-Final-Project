"""Health check used by the Application Load Balancer.

Returns 200 only when the database answers, so the load balancer stops sending
traffic to an instance that has lost its database connection.
"""
from flask import Blueprint, current_app
from sqlalchemy import text

from .extensions import db

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": "reachable",
            "instance": current_app.config.get("INSTANCE_ID"),
            "zone": current_app.config.get("AVAILABILITY_ZONE"),
        }, 200
    except Exception:
        current_app.logger.exception("Health check failed: database unreachable")
        db.session.rollback()
        return {"status": "error", "database": "unreachable"}, 503
