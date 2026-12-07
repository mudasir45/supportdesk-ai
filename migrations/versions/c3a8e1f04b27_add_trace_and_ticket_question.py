"""add message trace and ticket question fields

Revision ID: c3a8e1f04b27
Revises: b7e1c9a04d12
Create Date: 2026-12-06 23:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c3a8e1f04b27"
down_revision: Union[str, Sequence[str], None] = "b7e1c9a04d12"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "message",
        sa.Column("trace", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column("handoffticket", sa.Column("message_id", sa.Uuid(), nullable=True))
    op.add_column("handoffticket", sa.Column("question", sa.Text(), nullable=True))
    op.add_column("handoffticket", sa.Column("summary", sa.Text(), nullable=True))
    op.create_foreign_key(
        "handoffticket_message_id_fkey",
        "handoffticket",
        "message",
        ["message_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint("handoffticket_message_id_fkey", "handoffticket", type_="foreignkey")
    op.drop_column("handoffticket", "summary")
    op.drop_column("handoffticket", "question")
    op.drop_column("handoffticket", "message_id")
    op.drop_column("message", "trace")
