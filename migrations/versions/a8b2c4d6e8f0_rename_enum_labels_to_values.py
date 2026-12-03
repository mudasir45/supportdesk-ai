"""rename postgres enum labels to python enum values

Revision ID: a8b2c4d6e8f0
Revises: c5e4f9721cd3
Create Date: 2026-12-03 16:32:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "a8b2c4d6e8f0"
down_revision: Union[str, Sequence[str], None] = "c5e4f9721cd3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RENAMES = (
    ("sourcetype", "PDF", "pdf"),
    ("sourcetype", "TXT", "txt"),
    ("sourcetype", "MARKDOWN", "markdown"),
    ("handoffreason", "LOW_CONFIDENCE", "low_confidence"),
    ("handoffreason", "NOT_IN_DOCS", "not_in_docs"),
    ("handoffreason", "USER_REQUESTED", "user_requested"),
    ("handoffstatus", "OPEN", "open"),
    ("handoffstatus", "CLOSED", "closed"),
    ("messagerole", "USER", "user"),
    ("messagerole", "ASSISTANT", "assistant"),
    ("messagerole", "SYSTEM", "system"),
)


def upgrade() -> None:
    for type_name, old, new in RENAMES:
        op.execute(f"ALTER TYPE {type_name} RENAME VALUE '{old}' TO '{new}'")


def downgrade() -> None:
    for type_name, old, new in reversed(RENAMES):
        op.execute(f"ALTER TYPE {type_name} RENAME VALUE '{new}' TO '{old}'")
