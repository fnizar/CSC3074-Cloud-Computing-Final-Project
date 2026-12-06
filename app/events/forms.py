from datetime import datetime

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    DateTimeLocalField,
    IntegerField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError


class EventForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=5000)])
    venue = StringField("Venue", validators=[DataRequired(), Length(max=200)])
    # Choices come from the campus plan (app/campus.py); an id not in the plan is rejected.
    building_id = SelectField("Building on the campus map", choices=[], default="", validate_choice=True)
    room = StringField("Room", validators=[Optional(), Length(max=60)])
    directions = StringField("Getting there", validators=[Optional(), Length(max=300)])
    starts_at = DateTimeLocalField("Date and time", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    capacity = IntegerField("Capacity", validators=[DataRequired(), NumberRange(min=1, max=100000)])
    poster = FileField(
        "Poster image (JPG, PNG or WebP, up to 5 MB)",
        validators=[FileAllowed(["jpg", "jpeg", "png", "webp"], "Images only: JPG, PNG or WebP.")],
    )
    submit = SubmitField("Save event")

    def __init__(self, *args, seats_taken=0, **kwargs):
        from ..campus import building_choices

        super().__init__(*args, **kwargs)
        self._seats_taken = seats_taken
        self.building_id.choices = building_choices()
        if self.building_id.data is None:
            # Event without a building (or the field not sent): same as "Not on the map".
            self.building_id.data = ""

    def validate_starts_at(self, field):
        if field.data and field.data < datetime.now():
            raise ValidationError("The event must start in the future.")

    def validate_capacity(self, field):
        if field.data is not None and field.data < self._seats_taken:
            raise ValidationError(
                f"{self._seats_taken} students are already registered; capacity cannot be lower."
            )

    def validate_poster(self, field):
        from flask import current_app
        from PIL import Image

        file = field.data
        if not file or not getattr(file, "filename", ""):
            return
        data = file.read()
        file.seek(0)
        if len(data) > current_app.config["MAX_POSTER_BYTES"]:
            raise ValidationError("The poster must be 5 MB or smaller.")
        try:
            # Check the file really is an image, not just named like one.
            import io
            Image.open(io.BytesIO(data)).verify()
        except Exception:
            raise ValidationError("This file is not a valid image.")
