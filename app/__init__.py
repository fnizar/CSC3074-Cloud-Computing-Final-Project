"""Campus Event Registration – Flask application factory."""
from flask import Flask, render_template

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
    from .commands import create_admin

    app.cli.add_command(create_admin)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    from .auth import bp as auth_bp
    from .health import bp as health_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
