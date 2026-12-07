"""add a simple-config tsvector and a business index on chunks

Revision ID: e6c3b8d92f01
Revises: d5b2a7c81e90
Create Date: 2026-12-06 23:50:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "e6c3b8d92f01"
down_revision: Union[str, Sequence[str], None] = "d5b2a7c81e90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE documentchunk ADD COLUMN search_vector tsvector "
        "GENERATED ALWAYS AS (to_tsvector('simple', coalesce(chunk_text, ''))) STORED"
    )
    op.execute(
        "CREATE INDEX documentchunk_search_vector_idx "
        "ON documentchunk USING GIN (search_vector)"
    )
    op.create_index("documentchunk_business_id_idx", "documentchunk", ["business_id"])


def downgrade() -> None:
    op.drop_index("documentchunk_business_id_idx", table_name="documentchunk")
    op.execute("DROP INDEX IF EXISTS documentchunk_search_vector_idx")
    op.execute("ALTER TABLE documentchunk DROP COLUMN IF EXISTS search_vector")
