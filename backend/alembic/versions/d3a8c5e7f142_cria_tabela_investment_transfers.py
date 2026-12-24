"""cria tabela investment_transfers

Revision ID: d3a8c5e7f142
Revises: b6d0f3a9e215
Create Date: 2026-12-24 18:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd3a8c5e7f142'
down_revision: Union[str, None] = 'b6d0f3a9e215'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # A tabela pode já existir: a API cria as que faltam ao iniciar.
    op.create_table('investment_transfers',
    sa.Column('investment_id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.ForeignKeyConstraint(['investment_id'], ['investments.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('investment_id'),
    if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table('investment_transfers')
