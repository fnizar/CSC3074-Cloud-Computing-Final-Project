"""Campus Event Registration – Flask application factory."""
from flask import Flask, abort, render_template, send_from_directory

from .config import Config
from .extensions import csrf, db, login_manager, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)

    from . import models
    from .commands import clean_load_test, create_admin, safe_upgrade, seed_load_test

    app.cli.add_command(create_admin)
    app.cli.add_command(safe_upgrade)
    app.cli.add_command(seed_load_test)
    app.cli.add_command(clean_load_test)

    from .demo import clean_demo, seed_demo
    app.cli.add_command(seed_demo)
    app.cli.add_command(clean_demo)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    from .admin import bp as admin_bp
    from .auth import bp as auth_bp
    from .events import bp as events_bp
    from .health import bp as health_bp
    from .registrations import bp as registrations_bp

    from . import security_headers

    security_headers.init_app(app)
    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(registrations_bp)
    app.register_blueprint(admin_bp)

    from .instance_info import app_version, detect

    if app.config.get("DETECT_INSTANCE", True):
        app.config["INSTANCE_ID"], app.config["AVAILABILITY_ZONE"] = detect()
    else:
        app.config["INSTANCE_ID"], app.config["AVAILABILITY_ZONE"] = "local", "local"
    app.config["APP_VERSION"] = app_version()

    from .logging_setup import init_logging
    init_logging(app)

    @app.context_processor
    def instance_details():
        return {
            "instance_id": app.config["INSTANCE_ID"],
            "availability_zone": app.config["AVAILABILITY_ZONE"],
            "app_version": app.config["APP_VERSION"],
        }

    from .timeutil import time_label
    app.add_template_filter(time_label, "time_label")

    @app.context_processor
    def current_time():
        from datetime import datetime
        return {"now": datetime.now()}

    @app.context_processor
    def storage_helpers():
        from . import storage
        return {"file_url": storage.url_for_key}

    @app.get("/files/<path:key>")
    def local_file(key):
        """Serves locally stored files. Only used when S3_BUCKET is not set."""
        if app.config.get("S3_BUCKET"):
            abort(404)
        from . import storage
        return send_from_directory(storage.local_root(), key)

    @app.errorhandler(413)
    def too_large(_error):
        return render_template("error.html", code=413, message="That file is too large. Posters must be 5 MB or smaller."), 413

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("error.html", code=500, message="Something went wrong on our side. Please try again."), 500

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="You do not have access to this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Page not found."), 404

    return app
