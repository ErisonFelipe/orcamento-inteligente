"""cria tabela budgets

Revision ID: c4f1a7e2b930
Revises: 9207ae3c54ee
Create Date: 2026-12-24 15:40:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4f1a7e2b930'
down_revision: Union[str, None] = '9207ae3c54ee'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # A API também cria tabelas que faltam ao iniciar (create_all), então a
    # tabela pode já existir quando esta migração rodar.
    op.create_table('budgets',
    sa.Column('category_id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('monthly_limit', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['categories.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('category_id'),
    if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table('budgets')
