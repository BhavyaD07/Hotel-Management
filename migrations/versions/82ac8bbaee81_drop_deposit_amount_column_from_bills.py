"""drop deposit_amount column from bills

Revision ID: 82ac8bbaee81
Revises: 37313afc1ab8
Create Date: 2026-11-30 11:53:15.491861

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '82ac8bbaee81'
down_revision: Union[str, Sequence[str], None] = '37313afc1ab8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column('bills', 'deposit_amount')


def downgrade() -> None:
    op.add_column(
        'bills',
        sa.Column('deposit_amount', sa.Float(), nullable=True)
    )