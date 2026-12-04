"""Sign up, log in and log out.

Sessions are signed cookies (Flask-Login) using APP_SECRET_KEY, so every EC2
instance behind the load balancer can read a session created by any other instance.
"""
from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import User
from . import bp
from .forms import LoginForm, SignupForm


def _safe_next(target):
    """Only follow ?next= links that stay on this site (blocks open redirects)."""
    if target and not urlsplit(target).netloc and target.startswith("/"):
        return target
    return url_for("events.list_events")


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("events.list_events"))
    form = SignupForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(), email=form.email.data.strip().lower())
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            # The unique email rule in the database catches duplicates, even two at once.
            db.session.rollback()
            form.email.errors.append("An account with this email already exists.")
            return render_template("auth/signup.html", form=form), 400
        login_user(user)
        flash("Welcome! Your account has been created.", "success")
        return redirect(url_for("events.list_events"))
    return render_template("auth/signup.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("events.list_events"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(select(User).where(User.email == form.email.data.strip().lower()))
        if user is None or not user.check_password(form.password.data):
            # Same message for both cases, so the page does not reveal which emails exist.
            flash("Incorrect email or password.", "error")
            return render_template("auth/login.html", form=form), 401
        login_user(user)
        return redirect(_safe_next(request.args.get("next")))
    return render_template("auth/login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
