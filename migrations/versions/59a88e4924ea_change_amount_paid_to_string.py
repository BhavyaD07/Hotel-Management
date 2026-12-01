"""change amount_paid to string

Revision ID: 59a88e4924ea
Revises: 82ac8bbaee81
Create Date: 2026-11-30 15:14:17.234271

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '59a88e4924ea'
down_revision: Union[str, Sequence[str], None] = '82ac8bbaee81'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
