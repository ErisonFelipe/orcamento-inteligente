"""cria tabela login_failures

Revision ID: a27c9e4d1f58
Revises: e81b5d3c6a47
Create Date: 2026-12-24 16:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a27c9e4d1f58'
down_revision: Union[str, None] = 'e81b5d3c6a47'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # A tabela pode já existir: a API cria as que faltam ao iniciar.
    op.create_table('login_failures',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('client', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    if_not_exists=True,
    )
    op.create_index(op.f('ix_login_failures_client'), 'login_failures', ['client'], unique=False, if_not_exists=True)


def downgrade() -> None:
    op.drop_table('login_failures')
