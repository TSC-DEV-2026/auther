"""marca o instante em que o refresh foi revogado

Revision ID: 0002_refresh_revoked_at
Revises: 0001_create_people
Create Date: 2026-11-30

"""

from alembic import op
import sqlalchemy as sa


revision = "0002_refresh_revoked_at"
down_revision = "0001_create_people"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("refresh_tokens", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("refresh_tokens", "revoked_at")
