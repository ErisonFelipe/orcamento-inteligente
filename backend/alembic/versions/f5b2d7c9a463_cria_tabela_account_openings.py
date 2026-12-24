"""cria tabela account_openings

Revision ID: f5b2d7c9a463
Revises: d3a8c5e7f142
Create Date: 2026-12-24 19:15:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f5b2d7c9a463'
down_revision: Union[str, None] = 'd3a8c5e7f142'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # A tabela pode já existir: a API cria as que faltam ao iniciar.
    op.create_table('account_openings',
    sa.Column('account_id', sa.String(length=64), nullable=False),
    sa.Column('label', sa.String(length=100), nullable=False),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('date', sa.Date(), nullable=False),
    sa.PrimaryKeyConstraint('account_id'),
    if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table('account_openings')
