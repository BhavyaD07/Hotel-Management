"""remove deposit_amount from bills

Revision ID: 37313afc1ab8
Revises: 52d2167b656e
Create Date: 2026-11-30 11:50:59.963413

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '37313afc1ab8'
down_revision: Union[str, Sequence[str], None] = '52d2167b656e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column('bills', 'deposit_amount')


def downgrade() -> None:
    op.add_column(
        'bills',
        sa.Column('deposit_amount', sa.Float(), nullable=True)
    )