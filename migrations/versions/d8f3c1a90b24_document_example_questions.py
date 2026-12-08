"""document example questions for the business profile

Revision ID: d8f3c1a90b24
Revises: c4d8a2b61e90
Create Date: 2026-12-08 14:45:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d8f3c1a90b24"
down_revision: Union[str, Sequence[str], None] = "c4d8a2b61e90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "document",
        sa.Column(
            "example_questions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("document", "example_questions")
