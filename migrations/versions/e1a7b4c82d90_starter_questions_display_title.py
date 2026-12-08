"""starter questions and document display title

Revision ID: e1a7b4c82d90
Revises: d8f3c1a90b24
Create Date: 2026-12-08 17:50:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e1a7b4c82d90"
down_revision: Union[str, Sequence[str], None] = "d8f3c1a90b24"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "document",
        sa.Column("display_title", sa.String(), nullable=True),
    )
    op.add_column(
        "business",
        sa.Column(
            "starter_questions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("business", "starter_questions")
    op.drop_column("document", "display_title")
