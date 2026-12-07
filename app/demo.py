"""Demo data for screenshots and the live presentation.

    flask --app app:create_app seed-demo     # add realistic events, posters, students
    flask --app app:create_app clean-demo    # remove all of it again

Creates campus events with generated posters (drawn here, so there are no
copyright issues), demo students and registrations. The fill levels are chosen
so every badge appears: one event is full, one is almost full, others are partly
booked, and two are in the past (one with check-ins). Real users and events are
never touched. Safe to run twice.
"""
import io
import textwrap
from datetime import datetime, time, timedelta

import click
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from . import storage
from .extensions import db
from .models import Event, EventLike, Registration, User
from .tickets import make_ticket

DEMO_EMAIL = "demo-{n}@example.com"
DEMO_EMAIL_LIKE = "demo-%@example.com"
DEMO_PASSWORD = "demo12345"

FIRST_NAMES = [
    "Aisha", "Wei Ling", "Arjun", "Nurul", "Daniel", "Mei", "Farhan", "Priya", "Jun Hao", "Siti",
    "Ethan", "Kavya", "Hafiz", "Chloe", "Ravi", "Amira", "Jia Yi", "Omar", "Sofia", "Kumar",
]
LAST_NAMES = ["Rahman", "Tan", "Nair", "Lim", "Ismail", "Wong", "Kaur", "Lee", "Hassan", "Chong"]

# Where each demo venue sits on the sample campus plan (app/static/campus/campus.json):
# (building id, room, directions). Venues not listed here have no building and show no map.
DEMO_PLACES = {
    "Auditorium A": ("A", "A-G01", "From the main entrance, follow the main walk north; Block A is on the left past the lawn."),
    "Innovation Lab": ("C", "C-3-05", "Take the lift in the Computing Centre to Level 3."),
    "Student Lounge": ("D", None, "Next to Campus Plaza, on the ground floor."),
    "Grand Hall": ("E", None, "Two minutes from the main entrance; doors open 30 minutes before."),
    "Computer Lab 3": ("C", "C-2-03", "Computing Centre, Level 2, east wing."),
    "Computer Lab 1": ("C", "C-1-01", "Computing Centre, Level 1, by the stairs."),
}

# Sample organiser details for some demo events (made-up clubs; example.com / 555 numbers).
DEMO_ORGANISERS = {
    "Build on AWS Hackathon": {
        "organiser_name": "Cloud Computing Club (sample)",
        "contact_email": "cloudclub@example.com",
        "contact_phone": "+60 3-5555 0101",
        "instagram_url": "https://instagram.com/example",
        "linkedin_url": "https://linkedin.com/company/example",
        "website_url": "https://example.com/hackathon",
    },
    "Startup Pitch Night": {
        "organiser_name": "Entrepreneurship Society (sample)",
        "contact_email": "pitch@example.com",
        "facebook_url": "https://facebook.com/example",
        "tiktok_url": "https://tiktok.com/@example",
        "x_url": "https://x.com/example",
    },
}

# (title, venue, days from today, hour, capacity, registered, description, colours)
DEMO_EVENTS = [
    ("Cloud Careers Talk", "Auditorium A", 2, 14, 120, 58,
     "Engineers from local tech companies share how they got into cloud roles and what they look for in graduates.",
     ("#1E3A8A", "#2F55C8")),
    ("Build on AWS Hackathon", "Innovation Lab", 5, 9, 40, 34,
     "A one-day team hackathon. Bring a laptop and an idea; mentors and snacks provided.",
     ("#B45309", "#F59E0B")),
    ("Wellness Workshop: Exam Season", "Student Lounge", 1, 16, 25, 9,
     "Practical techniques for managing stress, sleep and focus before finals.",
     ("#0F766E", "#14B8A6")),
    ("Campus Photography Walk", "Main Entrance", 9, 8, 15, 15,
     "An early-morning walk around campus with tips on composition and light.",
     ("#7C2D12", "#EA580C")),
    ("Startup Pitch Night", "Grand Hall", 14, 19, 200, 46,
     "Student founders pitch to a panel of investors. Audience vote for the best pitch.",
     ("#312E81", "#6366F1")),
    ("Python for Data Analysis Bootcamp", "Computer Lab 3", 21, 10, 30, 8,
     "Hands-on introduction to pandas and charts. No experience needed.",
     ("#1E3A8A", "#F59E0B")),
    ("Orientation Welcome Party", "Campus Plaza", -20, 18, 300, 60,
     "Music, food stalls and club booths to welcome new students.",
     ("#9D174D", "#EC4899")),
    ("Capture the Flag: Cyber Security", "Computer Lab 1", -7, 13, 50, 32,
     "Teams solve security puzzles against the clock.",
     ("#14532D", "#22C55E")),
]


def _hex(colour):
    colour = colour.lstrip("#")
    return tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4))


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # very old Pillow
        return ImageFont.load_default()


def make_poster(title, venue, starts_at, colours):
    """Draw a simple 1200x675 (16:9) PNG poster: gradient, circles, title, date and venue."""
    width, height = 1200, 675
    top, bottom = _hex(colours[0]), _hex(colours[1])
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shapes = ImageDraw.Draw(overlay)
    shapes.ellipse((820, -160, 1320, 340), fill=(255, 255, 255, 40))
    shapes.ellipse((900, 380, 1260, 740), fill=(255, 255, 255, 28))
    image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(image)

    lines = textwrap.wrap(title.upper(), width=18)
    y = 330 - len(lines) * 44
    for line in lines:
        draw.text((72, y), line, font=_font(76), fill=(255, 255, 255))
        y += 88
    draw.rectangle((72, y + 18, 220, y + 28), fill=(255, 255, 255))
    draw.text((72, 540), starts_at.strftime("%a %d %b %Y · %I:%M %p"), font=_font(32), fill=(255, 255, 255))
    draw.text((72, 590), venue, font=_font(32), fill=(255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def _demo_students(count):
    password_hash = generate_password_hash(DEMO_PASSWORD)  # hashed once: scrypt is slow on purpose
    existing = {u.email: u for u in db.session.scalars(select(User).where(User.email.like(DEMO_EMAIL_LIKE)))}
    students = []
    for n in range(1, count + 1):
        email = DEMO_EMAIL.format(n=n)
        user = existing.get(email)
        if user is None:
            name = f"{FIRST_NAMES[(n - 1) % len(FIRST_NAMES)]} {LAST_NAMES[(n - 1) // 2 % len(LAST_NAMES)]}"
            user = User(name=name, email=email, role="student", password_hash=password_hash)
            db.session.add(user)
        students.append(user)
    db.session.flush()
    return students


def _add_demo_likes(event, students, registered):
    """Some "Interested" marks (about half the registrations), so "Most popular" has data."""
    for student in students[:registered // 2]:
        db.session.add(EventLike(event_id=event.id, user_id=student.id))


@click.command("seed-demo")
def seed_demo():
    """Add realistic demo events, posters, students and registrations."""
    owner = db.session.scalar(select(User).where(User.role == "admin").order_by(User.id))
    if owner is None:
        raise click.ClickException("Create an admin first: flask create-admin")

    students = _demo_students(max(e[5] for e in DEMO_EVENTS))
    today = datetime.now().date()
    created = 0
    for title, venue, days, hour, capacity, registered, description, colours in DEMO_EVENTS:
        building_id, room, directions = DEMO_PLACES.get(venue, (None, None, None))
        existing = db.session.scalar(
            select(Event).where(Event.title == title, Event.description == description))
        organiser = DEMO_ORGANISERS.get(title, {})
        if existing:
            if existing.building_id is None and building_id:
                # Seeded before the campus map existed: put it on the map now.
                existing.building_id, existing.room, existing.directions = building_id, room, directions
            if organiser and not existing.organiser_name:
                for name, value in organiser.items():
                    setattr(existing, name, value)
            if not existing.likes:
                _add_demo_likes(existing, students, registered)
            continue  # already seeded
        starts_at = datetime.combine(today + timedelta(days=days), time(hour, 0))
        event = Event(title=title, venue=venue, starts_at=starts_at, capacity=capacity,
                      description=description, created_by=owner.id,
                      building_id=building_id, room=room, directions=directions, **organiser)
        db.session.add(event)
        db.session.flush()

        key = storage.poster_key(event.id, "poster.png")
        storage.save(key, make_poster(title, venue, starts_at, colours), "image/png")
        event.poster_key = key

        past = days < 0
        for i, student in enumerate(students[:registered]):
            # Past events: about two thirds checked in at the door.
            status = "checked_in" if past and i % 3 != 2 else "registered"
            db.session.add(Registration(event_id=event.id, user_id=student.id, status=status))
        event.seats_taken = registered
        _add_demo_likes(event, students, registered)
        created += 1
    db.session.commit()

    # QR tickets for the first demo student, who is the one to log in as during the demo.
    first = students[0]
    for registration in db.session.scalars(select(Registration).where(
            Registration.user_id == first.id, Registration.ticket_key.is_(None),
            Registration.status != "cancelled")):
        make_ticket(registration.id)

    click.echo(f"Demo data ready: {created} new events ({len(DEMO_EVENTS)} in total), "
               f"{len(students)} demo students.")
    click.echo(f"Log in as a demo student: {DEMO_EMAIL.format(n=1)} / {DEMO_PASSWORD}")


@click.command("clean-demo")
def clean_demo():
    """Remove every demo event, poster, ticket, registration and demo student."""
    # Demo events are recognised by their exact title and description pair.
    events = [e for t, _, _, _, _, _, d, _ in DEMO_EVENTS
              for e in db.session.scalars(select(Event).where(Event.title == t, Event.description == d))]
    # Events from the first version of seed-demo carried this note in their description.
    events += list(db.session.scalars(select(Event).where(
        Event.description.like("%Demo data: remove with flask clean-demo.%"))))
    user_ids = list(db.session.scalars(select(User.id).where(User.email.like(DEMO_EMAIL_LIKE))))
    keys = [e.poster_key for e in events if e.poster_key]
    for event in events:
        keys += [r.ticket_key for r in event.registrations if r.ticket_key]
        db.session.delete(event)  # also deletes its registrations
    db.session.flush()

    # Demo students registered for a real event: give the place back before deleting them.
    leftover = list(db.session.scalars(select(Registration).where(Registration.user_id.in_(user_ids)))) if user_ids else []
    for registration in leftover:
        if registration.status != "cancelled":
            event = db.session.get(Event, registration.event_id)
            event.seats_taken = max(0, event.seats_taken - 1)
        if registration.ticket_key:
            keys.append(registration.ticket_key)
        db.session.delete(registration)
    for user in db.session.scalars(select(User).where(User.id.in_(user_ids))) if user_ids else []:
        db.session.delete(user)
    db.session.commit()
    for key in set(keys):
        storage.delete(key)
    click.echo(f"Removed {len(events)} demo events and {len(user_ids)} demo students.")
