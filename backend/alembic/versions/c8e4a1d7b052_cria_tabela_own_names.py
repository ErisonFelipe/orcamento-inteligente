"""cria tabela own_names

Revision ID: c8e4a1d7b052
Revises: f5b2d7c9a463
Create Date: 2026-12-24 19:50:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c8e4a1d7b052'
down_revision: Union[str, None] = 'f5b2d7c9a463'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # A tabela pode já existir: a API cria as que faltam ao iniciar.
    op.create_table('own_names',
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.PrimaryKeyConstraint('name'),
    if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table('own_names')
