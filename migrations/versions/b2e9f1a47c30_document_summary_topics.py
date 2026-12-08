"""document summary, topics, and pending status heal

Revision ID: b2e9f1a47c30
Revises: a1c4e8f02b56
Create Date: 2026-12-08 13:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b2e9f1a47c30"
down_revision: Union[str, Sequence[str], None] = "a1c4e8f02b56"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("document", sa.Column("summary", sa.Text(), nullable=True))
    op.add_column(
        "document",
        sa.Column("topics", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.execute(
        """
        UPDATE document
        SET status = 'processed'
        WHERE status IN ('pending', 'processing')
          AND EXISTS (
            SELECT 1 FROM documentchunk
            WHERE documentchunk.document_id = document.id
          )
        """
    )
    op.execute(
        """
        UPDATE document
        SET status = 'failed'
        WHERE status IN ('pending', 'processing')
        """
    )


def downgrade() -> None:
    op.drop_column("document", "topics")
    op.drop_column("document", "summary")
