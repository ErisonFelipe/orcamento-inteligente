"""
Modelo ORM da tabela `investments`.
Representa um aporte ou registro de investimento.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.ownership import Owned
from app.models.investment_transfer import InvestmentTransfer


class Investment(Owned, Base):
    """Modelo ORM da tabela `investments`."""

    __tablename__ = "investments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False) # Ex: Tesouro Direto, PETR4
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # Ex: Renda Fixa, Ações, Cripto
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    
    current_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )

    transfer: Mapped[InvestmentTransfer | None] = relationship(
        cascade="all, delete-orphan", lazy="selectin", uselist=False
    )

    @property
    def from_account(self) -> Decimal:
        """Quanto deste investimento saiu da conta corrente."""
        return self.transfer.amount if self.transfer else self.amount

    @from_account.setter
    def from_account(self, value: Decimal | None) -> None:
        self.transfer = None if value is None else InvestmentTransfer(amount=value)

    def __repr__(self) -> str:
        return f"<Investment id={self.id} name='{self.name}' amount={self.amount}>"