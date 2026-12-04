"""Command-line tools, run with: flask --app app:create_app <command>."""
import click
from sqlalchemy import select

from .extensions import db
from .models import User


@click.command("create-admin")
@click.option("--name", prompt="Admin name")
@click.option("--email", prompt="Admin email")
@click.password_option("--password", prompt="Admin password")
def create_admin(name, email, password):
    """Create the first administrator account (or promote an existing user)."""
    email = email.strip().lower()
    user = db.session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(name=name.strip(), email=email)
        db.session.add(user)
    user.role = "admin"
    user.set_password(password)
    db.session.commit()
    click.echo(f"Admin account ready: {email}")
