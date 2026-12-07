"""drop unique constraint on business.description

Revision ID: b7e1c9a04d12
Revises: d4f8a1c2e6b0
Create Date: 2026-12-06 19:40:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "b7e1c9a04d12"
down_revision: Union[str, Sequence[str], None] = "d4f8a1c2e6b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("business_description_key", "business", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint("business_description_key", "business", ["description"])
