"""conta das transacoes e desfazer

Acrescenta a conta (opcional) às transações e a tabela que permite desfazer
exclusões e ações em massa. Nenhum dado existente é alterado.

Revision ID: a9d4e7b1c826
Revises: e2c6b9d4f703
Create Date: 2027-01-01 19:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a9d4e7b1c826'
down_revision: Union[str, None] = 'e2c6b9d4f703'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('transactions', sa.Column('account', sa.String(length=100), nullable=True))
    op.create_table(
        'undo_batches',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('payload', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_undo_batches_user_id', 'undo_batches', ['user_id'])


def downgrade() -> None:
    op.drop_table('undo_batches')
    op.drop_column('transactions', 'account')
