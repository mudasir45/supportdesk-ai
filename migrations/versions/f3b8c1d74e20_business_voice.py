"""business voice: assistant or first person

Revision ID: f3b8c1d74e20
Revises: e1a7b4c82d90
Create Date: 2026-12-08 18:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f3b8c1d74e20"
down_revision: Union[str, Sequence[str], None] = "e1a7b4c82d90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    voice = postgresql.ENUM(
        "assistant",
        "first_person",
        name="businessvoice",
    )
    voice.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "business",
        sa.Column(
            "voice",
            voice,
            nullable=False,
            server_default="assistant",
        ),
    )


def downgrade() -> None:
    op.drop_column("business", "voice")
    postgresql.ENUM(name="businessvoice").drop(op.get_bind(), checkfirst=True)
