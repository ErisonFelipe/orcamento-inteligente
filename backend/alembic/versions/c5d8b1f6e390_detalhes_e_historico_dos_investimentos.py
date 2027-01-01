"""detalhes e historico dos investimentos

Acrescenta taxa, liquidez, vencimento e quantidade (todos opcionais) aos
investimentos e a tabela de movimentações. Nenhum dado existente é alterado.

Revision ID: c5d8b1f6e390
Revises: b7e2f9a4c613
Create Date: 2027-01-01 23:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c5d8b1f6e390'
down_revision: Union[str, None] = 'b7e2f9a4c613'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('investments', sa.Column('rate', sa.String(length=60), nullable=True))
    op.add_column('investments', sa.Column('liquidity', sa.String(length=20), nullable=True))
    op.add_column('investments', sa.Column('maturity', sa.Date(), nullable=True))
    op.add_column('investments', sa.Column('quantity', sa.Numeric(precision=18, scale=8), nullable=True))
    op.create_table(
        'investment_events',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('investment_id', sa.Integer(), sa.ForeignKey('investments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('batch', sa.String(length=32), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('route', sa.String(length=20), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('cost_change', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('value_change', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('quantity_change', sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column('pending_change', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for column in ('user_id', 'investment_id', 'batch'):
        op.create_index(f'ix_investment_events_{column}', 'investment_events', [column])


def downgrade() -> None:
    op.drop_table('investment_events')
    for column in ('quantity', 'maturity', 'liquidity', 'rate'):
        op.drop_column('investments', column)
