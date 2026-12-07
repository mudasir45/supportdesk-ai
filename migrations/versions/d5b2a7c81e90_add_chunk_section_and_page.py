"""add section path and page number to document chunks

Revision ID: d5b2a7c81e90
Revises: c3a8e1f04b27
Create Date: 2026-12-06 23:40:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d5b2a7c81e90"
down_revision: Union[str, Sequence[str], None] = "c3a8e1f04b27"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("documentchunk", sa.Column("section_path", sa.Text(), nullable=True))
    op.add_column("documentchunk", sa.Column("page_number", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("documentchunk", "page_number")
    op.drop_column("documentchunk", "section_path")
