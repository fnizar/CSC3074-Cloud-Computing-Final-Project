import pytest

from app import create_app
from app.config import Config
from app.extensions import db


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    WTF_CSRF_ENABLED = False
    DETECT_INSTANCE = False


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def signup(client, email="student@example.com", password="password123", name="Test Student"):
    return client.post(
        "/signup",
        data={"name": name, "email": email, "password": password, "confirm": password},
    )


def login(client, email="student@example.com", password="password123"):
    return client.post("/login", data={"email": email, "password": password})


def make_admin(email="admin@example.com", password="adminpass123"):
    from app.models import User
    admin = User(name="Admin", email=email, role="admin")
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    return admin
