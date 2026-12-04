"""rename converstation table to conversation

Revision ID: d4f8a1c2e6b0
Revises: ecadb270bb49
Create Date: 2026-12-04 08:18:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "d4f8a1c2e6b0"
down_revision: Union[str, Sequence[str], None] = "ecadb270bb49"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint("message_conversation_id_fkey", "message", type_="foreignkey")
    op.drop_constraint(
        "handoffticket_conversation_id_fkey", "handoffticket", type_="foreignkey"
    )
    op.rename_table("converstation", "conversation")
    op.execute(
        "ALTER TABLE conversation RENAME CONSTRAINT converstation_pkey TO conversation_pkey"
    )
    op.execute(
        "ALTER TABLE conversation RENAME CONSTRAINT converstation_business_id_fkey "
        "TO conversation_business_id_fkey"
    )
    op.create_foreign_key(
        "message_conversation_id_fkey",
        "message",
        "conversation",
        ["conversation_id"],
        ["id"],
    )
    op.create_foreign_key(
        "handoffticket_conversation_id_fkey",
        "handoffticket",
        "conversation",
        ["conversation_id"],
        ["id"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("message_conversation_id_fkey", "message", type_="foreignkey")
    op.drop_constraint(
        "handoffticket_conversation_id_fkey", "handoffticket", type_="foreignkey"
    )
    op.execute(
        "ALTER TABLE conversation RENAME CONSTRAINT conversation_business_id_fkey "
        "TO converstation_business_id_fkey"
    )
    op.execute(
        "ALTER TABLE conversation RENAME CONSTRAINT conversation_pkey TO converstation_pkey"
    )
    op.rename_table("conversation", "converstation")
    op.create_foreign_key(
        "message_conversation_id_fkey",
        "message",
        "converstation",
        ["conversation_id"],
        ["id"],
    )
    op.create_foreign_key(
        "handoffticket_conversation_id_fkey",
        "handoffticket",
        "converstation",
        ["conversation_id"],
        ["id"],
    )
