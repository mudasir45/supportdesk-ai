"""add status field to Document

Revision ID: c5e4f9721cd3
Revises: cea3c0e37bba
Create Date: 2026-12-03 10:26:24.427138

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c5e4f9721cd3"
down_revision: Union[str, Sequence[str], None] = "cea3c0e37bba"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DOCUMENT_STATUS = sa.Enum(
    "pending",
    "processing",
    "processed",
    "failed",
    name="documentstatus",
)


def upgrade() -> None:
    bind = op.get_bind()
    DOCUMENT_STATUS.create(bind, checkfirst=True)
    op.add_column(
        "document",
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "processing",
                "processed",
                "failed",
                name="documentstatus",
                create_type=False,
            ),
            nullable=False,
            server_default="pending",
        ),
    )
    op.alter_column("document", "status", server_default=None)


def downgrade() -> None:
    op.drop_column("document", "status")
    DOCUMENT_STATUS.drop(op.get_bind(), checkfirst=True)