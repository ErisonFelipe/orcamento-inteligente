"""
Modelo ORM da tabela `investment_transfers`.

Guarda quanto de um investimento saiu da conta corrente, quando isso difere do
valor aportado. Sem registro aqui, o aporte inteiro saiu da conta.
O que não saiu nem está aguardando já era investimento antes do app.
"""

from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class InvestmentTransfer(Base):
    """Modelo ORM da tabela `investment_transfers`."""

    __tablename__ = "investment_transfers"

    investment_id: Mapped[int] = mapped_column(
        ForeignKey("investments.id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    # Quanto ainda vai sair da conta. Não entra em nenhum cálculo de saldo.
    pending: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0), server_default="0", nullable=False)
