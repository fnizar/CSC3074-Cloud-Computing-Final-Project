"""Add event_likes table ("Interested" button)

Revision ID: c3e5a7b9d024
Revises: b2d4f6a8c013
Create Date: 2026-12-07 10:00:00

Additive only: one new table. Servers still on the previous release never read it.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c3e5a7b9d024'
down_revision = 'b2d4f6a8c013'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'event_likes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('event_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('event_id', 'user_id', name='uq_event_likes_event_user'),
    )
    with op.batch_alter_table('event_likes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_event_likes_user_id'), ['user_id'], unique=False)


def downgrade():
    with op.batch_alter_table('event_likes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_event_likes_user_id'))
    op.drop_table('event_likes')
