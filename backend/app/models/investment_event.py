"""
Modelo ORM da tabela `investment_events`: o que aconteceu com um investimento
depois da aplicação inicial (aportes, resgates, proventos e atualizações).

As mudanças ficam gravadas como diferenças, para que dê para desfazê-las (veja
services/positions.py).
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import Owned


class InvestmentEvent(Owned, Base):
    """Modelo ORM da tabela `investment_events`."""

    __tablename__ = "investment_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    investment_id: Mapped[int] = mapped_column(
        ForeignKey("investments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # Movimentos entre um ativo e o caixa têm um evento de cada lado, no mesmo lote.
    batch: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    # contribution, withdrawal, income ou valuation.
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    # De onde o dinheiro veio ou para onde foi. Só "account" mexe no saldo em conta.
    route: Mapped[str] = mapped_column(String(20), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    cost_change: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0), nullable=False)
    value_change: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0), nullable=False)
    quantity_change: Mapped[Decimal] = mapped_column(Numeric(18, 8), default=Decimal(0), nullable=False)
    pending_change: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal(0), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
