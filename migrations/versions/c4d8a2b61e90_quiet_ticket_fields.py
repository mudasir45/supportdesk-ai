"""quiet ticket fields, trigger, and conversation links

Revision ID: c4d8a2b61e90
Revises: b2e9f1a47c30
Create Date: 2026-12-08 13:45:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c4d8a2b61e90"
down_revision: Union[str, Sequence[str], None] = "b2e9f1a47c30"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE handoffreason ADD VALUE IF NOT EXISTS 'frustrated'")

    trigger = postgresql.ENUM(
        "not_in_docs",
        "user_requested",
        "frustrated",
        name="tickettrigger",
    )
    trigger.create(op.get_bind(), checkfirst=True)

    op.add_column("handoffticket", sa.Column("topic", sa.Text(), nullable=True))
    op.add_column(
        "handoffticket",
        sa.Column(
            "trigger",
            trigger,
            nullable=False,
            server_default="not_in_docs",
        ),
    )
    op.add_column(
        "handoffticket",
        sa.Column("count", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column("handoffticket", sa.Column("first_seen", sa.DateTime(timezone=True), nullable=True))
    op.add_column("handoffticket", sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True))
    op.add_column("handoffticket", sa.Column("contact_email", sa.String(), nullable=True))
    op.add_column("handoffticket", sa.Column("admin_reply", sa.Text(), nullable=True))
    op.add_column("handoffticket", sa.Column("replied_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("handoffticket", sa.Column("normalized_question", sa.String(), nullable=True))
    op.create_index(
        "ix_handoffticket_normalized_question",
        "handoffticket",
        ["normalized_question"],
    )
    op.execute(
        """
        UPDATE handoffticket
        SET trigger = CASE
            WHEN reason = 'user_requested' THEN 'user_requested'::tickettrigger
            WHEN reason = 'frustrated' THEN 'frustrated'::tickettrigger
            ELSE 'not_in_docs'::tickettrigger
        END,
        first_seen = created_at,
        last_seen = created_at,
        admin_reply = owner_reply,
        topic = COALESCE(summary, left(COALESCE(question, ''), 80)),
        normalized_question = lower(regexp_replace(COALESCE(question, ''), '[^[:alnum:][:space:]]', '', 'g'))
        """
    )
    op.execute(
        """
        UPDATE handoffticket
        SET normalized_question = trim(regexp_replace(normalized_question, '\\s+', ' ', 'g'))
        WHERE normalized_question IS NOT NULL
        """
    )
    op.create_table(
        "ticketconversation",
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(["ticket_id"], ["handoffticket.id"]),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversation.id"]),
        sa.PrimaryKeyConstraint("ticket_id", "conversation_id"),
    )
    op.execute(
        """
        INSERT INTO ticketconversation (ticket_id, conversation_id)
        SELECT id, conversation_id FROM handoffticket
        """
    )


def downgrade() -> None:
    op.drop_table("ticketconversation")
    op.drop_index("ix_handoffticket_normalized_question", table_name="handoffticket")
    op.drop_column("handoffticket", "normalized_question")
    op.drop_column("handoffticket", "replied_at")
    op.drop_column("handoffticket", "admin_reply")
    op.drop_column("handoffticket", "contact_email")
    op.drop_column("handoffticket", "last_seen")
    op.drop_column("handoffticket", "first_seen")
    op.drop_column("handoffticket", "count")
    op.drop_column("handoffticket", "trigger")
    op.drop_column("handoffticket", "topic")
    postgresql.ENUM(name="tickettrigger").drop(op.get_bind(), checkfirst=True)
