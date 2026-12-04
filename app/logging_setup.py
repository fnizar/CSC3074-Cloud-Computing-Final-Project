"""Logging: one line per request, written to LOG_FILE on AWS.

Each line carries the instance ID, so a request can be traced in CloudWatch Logs
to the exact EC2 instance that served it. Locally, lines go to the terminal.
"""
import logging
import os
import time

from flask import g, request


def init_logging(app):
    log_file = os.environ.get("LOG_FILE")
    handler = logging.FileHandler(log_file) if log_file else logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    app.logger.handlers[:] = [handler]
    app.logger.setLevel(logging.INFO)
    app.logger.propagate = False

    if os.environ.get("BEHIND_PROXY"):
        # Behind the load balancer and Nginx: trust their forwarded headers so logs
        # show the student's real IP address instead of the load balancer's.
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=2, x_proto=1)

    @app.before_request
    def start_timer():
        g.request_started = time.perf_counter()

    @app.after_request
    def log_request(response):
        if request.path != "/health" or response.status_code != 200:  # keep health checks quiet
            duration_ms = (time.perf_counter() - g.get("request_started", time.perf_counter())) * 1000
            app.logger.info(
                "instance=%s ip=%s method=%s path=%s status=%s duration_ms=%.1f",
                app.config.get("INSTANCE_ID"), request.remote_addr, request.method,
                request.path, response.status_code, duration_ms,
            )
        return response
