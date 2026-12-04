"""Campus Event Registration – Flask application factory."""
from flask import Flask

from .config import Config
from .extensions import db, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401  (registers the tables with SQLAlchemy)
    from .commands import create_admin
    app.cli.add_command(create_admin)

    from .health import bp as health_bp
    app.register_blueprint(health_bp)

    @app.get("/")
    def index():
        return "<h1>Campus Event Registration</h1><p>The app is running.</p>"

    return app
