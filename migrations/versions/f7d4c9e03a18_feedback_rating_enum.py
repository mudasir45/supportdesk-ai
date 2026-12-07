"""store message feedback as helpful or not_helpful

Revision ID: f7d4c9e03a18
Revises: e6c3b8d92f01
Create Date: 2026-12-07 00:10:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f7d4c9e03a18"
down_revision: Union[str, Sequence[str], None] = "e6c3b8d92f01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

feedback_rating = postgresql.ENUM(
    "helpful",
    "not_helpful",
    name="feedbackrating",
    create_type=False,
)


def upgrade() -> None:
    feedback_rating.create(op.get_bind(), checkfirst=True)
    op.execute("UPDATE message SET feedback = 'helpful' WHERE feedback = 'up'")
    op.execute("UPDATE message SET feedback = 'not_helpful' WHERE feedback = 'down'")
    op.execute(
        "UPDATE message SET feedback = NULL "
        "WHERE feedback IS NOT NULL AND feedback NOT IN ('helpful', 'not_helpful')"
    )
    op.alter_column(
        "message",
        "feedback",
        existing_type=sa.String(),
        type_=feedback_rating,
        postgresql_using="feedback::feedbackrating",
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "message",
        "feedback",
        existing_type=feedback_rating,
        type_=sa.String(),
        postgresql_using="feedback::text",
        existing_nullable=True,
    )
    op.execute("UPDATE message SET feedback = 'up' WHERE feedback = 'helpful'")
    op.execute("UPDATE message SET feedback = 'down' WHERE feedback = 'not_helpful'")
    feedback_rating.drop(op.get_bind(), checkfirst=True)
