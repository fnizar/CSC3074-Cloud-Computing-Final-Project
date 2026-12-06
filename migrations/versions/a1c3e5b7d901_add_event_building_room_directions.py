"""Add building, room and directions to events (campus map)

Revision ID: a1c3e5b7d901
Revises: 6418649892e6
Create Date: 2026-12-06 12:00:00

Additive only: three new nullable columns. Servers still running the previous release
ignore them, so a rolling instance refresh is safe.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a1c3e5b7d901'
down_revision = '6418649892e6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('events', schema=None) as batch_op:
        batch_op.add_column(sa.Column('building_id', sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column('room', sa.String(length=60), nullable=True))
        batch_op.add_column(sa.Column('directions', sa.String(length=300), nullable=True))


def downgrade():
    with op.batch_alter_table('events', schema=None) as batch_op:
        batch_op.drop_column('directions')
        batch_op.drop_column('room')
        batch_op.drop_column('building_id')
