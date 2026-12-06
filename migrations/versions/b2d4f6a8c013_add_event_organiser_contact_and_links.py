"""Add organiser contact and social links to events

Revision ID: b2d4f6a8c013
Revises: a1c3e5b7d901
Create Date: 2026-12-06 16:00:00

Additive only: nine new nullable columns, so a rolling instance refresh is safe.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b2d4f6a8c013'
down_revision = 'a1c3e5b7d901'
branch_labels = None
depends_on = None

COLUMNS = [
    ('organiser_name', 120),
    ('contact_email', 255),
    ('contact_phone', 40),
    ('instagram_url', 300),
    ('facebook_url', 300),
    ('tiktok_url', 300),
    ('x_url', 300),
    ('linkedin_url', 300),
    ('website_url', 300),
]


def upgrade():
    with op.batch_alter_table('events', schema=None) as batch_op:
        for name, length in COLUMNS:
            batch_op.add_column(sa.Column(name, sa.String(length=length), nullable=True))


def downgrade():
    with op.batch_alter_table('events', schema=None) as batch_op:
        for name, _ in reversed(COLUMNS):
            batch_op.drop_column(name)
