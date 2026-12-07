"""Database tables: users, events, registrations and event likes."""
from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, Enum, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(
        Enum("student", "admin", name="user_role"), default="student", server_default="student"
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    registrations: Mapped[list["Registration"]] = relationship(back_populates="user")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


class Event(db.Model):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("capacity > 0", name="ck_events_capacity_positive"),
        CheckConstraint(
            "seats_taken >= 0 AND seats_taken <= capacity", name="ck_events_seats_within_capacity"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    venue: Mapped[str] = mapped_column(String(200))
    starts_at: Mapped[datetime]
    capacity: Mapped[int]
    # Kept in step with registrations by the capacity-safe registration transaction.
    seats_taken: Mapped[int] = mapped_column(default=0, server_default="0")
    poster_key: Mapped[str | None] = mapped_column(String(500))
    # Where on the campus plan (app/campus.py). All optional; old events have none.
    building_id: Mapped[str | None] = mapped_column(String(20))
    room: Mapped[str | None] = mapped_column(String(60))
    directions: Mapped[str | None] = mapped_column(String(300))
    # Organiser contact and social links (app/events/links.py checks them). All optional.
    organiser_name: Mapped[str | None] = mapped_column(String(120))
    contact_email: Mapped[str | None] = mapped_column(String(255))
    contact_phone: Mapped[str | None] = mapped_column(String(40))
    instagram_url: Mapped[str | None] = mapped_column(String(300))
    facebook_url: Mapped[str | None] = mapped_column(String(300))
    tiktok_url: Mapped[str | None] = mapped_column(String(300))
    x_url: Mapped[str | None] = mapped_column(String(300))
    linkedin_url: Mapped[str | None] = mapped_column(String(300))
    website_url: Mapped[str | None] = mapped_column(String(300))
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    # Deleting an event also deletes its registrations.
    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    # ... and its likes. The foreign keys also cascade in MySQL, which covers servers
    # still on the previous release and deleting a user.
    likes: Mapped[list["EventLike"]] = relationship(cascade="all, delete-orphan")

    @property
    def places_left(self):
        return self.capacity - self.seats_taken


class Registration(db.Model):
    __tablename__ = "registrations"
    __table_args__ = (
        # One registration row per student per event, even under concurrent requests.
        UniqueConstraint("event_id", "user_id", name="uq_registrations_event_user"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(
        Enum("registered", "cancelled", "checked_in", name="registration_status"),
        default="registered",
        server_default="registered",
    )
    ticket_key: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    event: Mapped["Event"] = relationship(back_populates="registrations")
    user: Mapped["User"] = relationship(back_populates="registrations")


class EventLike(db.Model):
    """A student's "Interested" mark on an event (app/likes.py)."""

    __tablename__ = "event_likes"
    __table_args__ = (
        # One like per student per event, even if two requests arrive at the same moment.
        UniqueConstraint("event_id", "user_id", name="uq_event_likes_event_user"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
