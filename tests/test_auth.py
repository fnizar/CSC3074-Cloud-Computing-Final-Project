from sqlalchemy import select

from app.extensions import db
from app.models import User
from conftest import login, signup


def test_signup_creates_student_with_hashed_password(client):
    response = signup(client)
    assert response.status_code == 302
    user = db.session.scalar(select(User).where(User.email == "student@example.com"))
    assert user.role == "student"
    assert user.password_hash != "password123"
    assert user.check_password("password123")


def test_signup_rejects_duplicate_email(client):
    signup(client)
    client.post("/logout")
    response = signup(client, email="STUDENT@example.com")
    assert response.status_code == 400
    assert b"already exists" in response.data


def test_signup_rejects_short_password(client):
    response = signup(client, password="short")
    assert response.status_code == 200
    assert db.session.scalar(select(User)) is None


def test_login_and_logout(client):
    signup(client)
    client.post("/logout")
    assert login(client).status_code == 302
    assert b"Test Student" in client.get("/").data
    client.post("/logout")
    assert b"Test Student" not in client.get("/").data


def test_login_wrong_password_is_rejected(client):
    signup(client)
    client.post("/logout")
    response = login(client, password="wrong-password")
    assert response.status_code == 401
    assert b"Incorrect email or password" in response.data


def test_login_ignores_external_next_link(client):
    signup(client)
    client.post("/logout")
    response = client.post(
        "/login?next=https://evil.example.com",
        data={"email": "student@example.com", "password": "password123"},
    )
    assert response.headers["Location"] == "/"
