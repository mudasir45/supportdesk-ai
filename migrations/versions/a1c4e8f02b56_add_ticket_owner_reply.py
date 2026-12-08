"""add owner reply to handoff tickets

Revision ID: a1c4e8f02b56
Revises: f7d4c9e03a18
Create Date: 2026-12-08 11:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1c4e8f02b56"
down_revision: Union[str, Sequence[str], None] = "f7d4c9e03a18"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("handoffticket", sa.Column("owner_reply", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("handoffticket", "owner_reply")
