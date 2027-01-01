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
from app.models.investment_event import InvestmentEvent
from app.models.investment_transfer import InvestmentTransfer


class Investment(Owned, Base):
    """Modelo ORM da tabela `investments`."""

    __tablename__ = "investments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False) # Ex: Tesouro Direto, PETR4
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # Ex: Renda Fixa, Ações, Cripto
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    
    current_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    # Renda fixa: "104% do CDI", "daily" ou "maturity", e o vencimento.
    rate: Mapped[str | None] = mapped_column(String(60), nullable=True)
    liquidity: Mapped[str | None] = mapped_column(String(20), nullable=True)
    maturity: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Ações e cotas. O preço médio é o aportado dividido pela quantidade.
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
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

    events: Mapped[list[InvestmentEvent]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by=InvestmentEvent.id
    )

    @property
    def opening_amount(self) -> Decimal:
        """A aplicação inicial: o que não veio de movimentações posteriores."""
        return self.amount - sum((e.cost_change for e in self.events), Decimal(0))

    @property
    def realized_profit(self) -> Decimal:
        """Lucro das vendas mais os proventos que saíram do investimento."""
        return sum((
            e.amount + e.cost_change if e.kind == "withdrawal" else e.amount
            for e in self.events if e.kind == "withdrawal" or (e.kind == "income" and e.route != "position")
        ), Decimal(0))

    @property
    def sold_cost(self) -> Decimal:
        """Custo do que foi resgatado e saiu dos investimentos."""
        return -sum((
            e.cost_change for e in self.events if e.kind == "withdrawal" and e.route in ("account", "none")
        ), Decimal(0))

    @property
    def from_account(self) -> Decimal:
        """Quanto deste investimento saiu da conta corrente."""
        return self.transfer.amount if self.transfer else self.amount

    @from_account.setter
    def from_account(self, value: Decimal | None) -> None:
        if value is None:
            self.transfer = None
        elif self.transfer:
            self.transfer.amount = value
        else:
            self.transfer = InvestmentTransfer(amount=value, pending=Decimal(0))

    @property
    def pending_debit(self) -> Decimal:
        """Quanto deste investimento ainda vai sair da conta corrente."""
        return self.transfer.pending if self.transfer else Decimal(0)

    @pending_debit.setter
    def pending_debit(self, value: Decimal) -> None:
        if self.transfer:
            self.transfer.pending = value
        elif value:
            self.transfer = InvestmentTransfer(amount=max(self.amount - value, Decimal(0)), pending=value)

    def __repr__(self) -> str:
        return f"<Investment id={self.id} name='{self.name}' amount={self.amount}>"