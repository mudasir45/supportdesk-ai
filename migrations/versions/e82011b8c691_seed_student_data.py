"""seed student data

Revision ID: e82011b8c691
Revises: 4667e82b7935
Create Date: 2026-11-30 11:59:21.497648

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = 'e82011b8c691'
down_revision: Union[str, Sequence[str], None] = '4667e82b7935'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None: 
    op.execute(""" 
    INSERT INTO student (first_name, last_name, major) VALUES 
    ('Alice', 'Johnson', 'Computer Science'), 
    ('Bob', 'Smith', 'Mathematics'), 
    ('Carol', 'Williams', 'Physics'), 
    ('David', 'Brown', 'Computer Science'), 
    ('Eva', 'Davis', 'Biology') """)
def downgrade() -> None: 
    op.execute(""" DELETE FROM student WHERE first_name IN ('Alice', 'Bob', 'Carol', 'David', 'Eva') """) 


def downgrade() -> None:
    """Downgrade schema."""
    pass
