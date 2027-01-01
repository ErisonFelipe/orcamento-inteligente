"""baixa dos aportes

Acrescenta quanto de cada aporte ainda vai sair da conta. Os investimentos que
não tinham saído da conta ficam aguardando a confirmação da pessoa. Nenhum
saldo muda.

Revision ID: b7e2f9a4c613
Revises: a9d4e7b1c826
Create Date: 2027-01-01 22:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e2f9a4c613'
down_revision: Union[str, None] = 'a9d4e7b1c826'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'investment_transfers',
        sa.Column('pending', sa.Numeric(precision=12, scale=2), server_default='0', nullable=False),
    )
    op.execute(
        "UPDATE investment_transfers SET pending = "
        "(SELECT amount FROM investments WHERE investments.id = investment_transfers.investment_id) "
        "WHERE amount = 0"
    )


def downgrade() -> None:
    op.drop_column('investment_transfers', 'pending')
