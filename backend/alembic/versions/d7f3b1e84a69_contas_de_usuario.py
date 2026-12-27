"""contas de usuario

Cria a tabela users e liga cada dado a uma conta. Os dados que já existem ficam
em uma conta sem senha, assumida pela primeira pessoa que se cadastrar.

Revision ID: d7f3b1e84a69
Revises: c8e4a1d7b052
Create Date: 2026-12-27 14:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd7f3b1e84a69'
down_revision: Union[str, None] = 'c8e4a1d7b052'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tabelas com id próprio, e tabelas em que o usuário passa a fazer parte da chave.
WITH_ID = ('balance_items', 'budgets', 'categories', 'investments', 'transactions')
WITH_KEY = {'account_openings': 'account_id', 'imported_transactions': 'external_id', 'own_names': 'name'}


def upgrade() -> None:
    op.create_table('users',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('email', sa.String(length=254), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('email'),
    )
    connection = op.get_bind()
    tables = (*WITH_ID, *WITH_KEY)
    owner = None
    if any(connection.scalar(sa.text(f'SELECT EXISTS (SELECT 1 FROM {table})')) for table in tables):
        owner = connection.scalar(sa.text(
            "INSERT INTO users (name, email) VALUES ('Dados anteriores', '') RETURNING id"
        ))

    for table in tables:
        op.add_column(table, sa.Column('user_id', sa.Integer(), nullable=True))
        if owner is not None:
            connection.execute(sa.text(f'UPDATE {table} SET user_id = :owner'), {'owner': owner})
        op.alter_column(table, 'user_id', nullable=False)
        op.create_foreign_key(f'{table}_user_id_fkey', table, 'users', ['user_id'], ['id'], ondelete='CASCADE')
    for table in WITH_ID:
        op.create_index(f'ix_{table}_user_id', table, ['user_id'])
    for table, key in WITH_KEY.items():
        op.drop_constraint(f'{table}_pkey', table, type_='primary')
        op.create_primary_key(f'{table}_pkey', table, ['user_id', key])

    op.drop_index('ix_categories_name', table_name='categories')
    op.create_unique_constraint('uq_categories_user_id_name', 'categories', ['user_id', 'name'])


def downgrade() -> None:
    # Com mais de uma conta, falha se duas usarem a mesma chave ou categoria.
    op.drop_constraint('uq_categories_user_id_name', 'categories', type_='unique')
    op.create_index('ix_categories_name', 'categories', ['name'], unique=True)
    for table, key in WITH_KEY.items():
        op.drop_constraint(f'{table}_pkey', table, type_='primary')
        op.create_primary_key(f'{table}_pkey', table, [key])
    for table in (*WITH_ID, *WITH_KEY):
        op.drop_column(table, 'user_id')
    op.drop_table('users')
