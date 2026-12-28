"""
Modelo ORM da tabela `balance_items`: bens e dívidas informados pelo usuário.

O saldo em conta, os investimentos e as parcelas já lançadas não ficam aqui.
Eles entram no balanço calculados a partir das outras tabelas.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import Owned


class BalanceItem(Owned, Base):
    """Modelo ORM da tabela `balance_items`."""

    __tablename__ = "balance_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # asset ou liability
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Ativo: quanto vale hoje. Passivo: quanto falta pagar, mais as parcelas
    # lançadas que já foram pagas (veja services/debt.py).
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    # Quanto põe (positivo) ou tira (negativo) do bolso por mês.
    monthly_flow: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )
