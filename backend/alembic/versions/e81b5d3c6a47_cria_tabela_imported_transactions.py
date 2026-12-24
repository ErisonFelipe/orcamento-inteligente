"""cria tabela imported_transactions

Revision ID: e81b5d3c6a47
Revises: c4f1a7e2b930
Create Date: 2026-12-24 15:50:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e81b5d3c6a47'
down_revision: Union[str, None] = 'c4f1a7e2b930'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # A tabela pode já existir: a API cria as que faltam ao iniciar.
    op.create_table('imported_transactions',
    sa.Column('external_id', sa.String(length=64), nullable=False),
    sa.Column('transaction_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['transaction_id'], ['transactions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('external_id'),
    if_not_exists=True,
    )
    op.create_index(op.f('ix_imported_transactions_transaction_id'), 'imported_transactions', ['transaction_id'], unique=False, if_not_exists=True)


def downgrade() -> None:
    op.drop_table('imported_transactions')
