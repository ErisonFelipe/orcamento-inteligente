"""parcelas das dividas

Liga cada parcela lançada nas transações à dívida do balanço que a originou.

Revision ID: e2c6b9d4f703
Revises: d7f3b1e84a69
Create Date: 2026-12-27 16:40:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2c6b9d4f703'
down_revision: Union[str, None] = 'd7f3b1e84a69'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('transactions', sa.Column('balance_item_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'transactions_balance_item_id_fkey', 'transactions', 'balance_items',
        ['balance_item_id'], ['id'], ondelete='SET NULL',
    )
    op.create_index('ix_transactions_balance_item_id', 'transactions', ['balance_item_id'])


def downgrade() -> None:
    # As parcelas já lançadas continuam nas transações, sem a ligação.
    op.drop_column('transactions', 'balance_item_id')
