"""
Modelo ORM da tabela `budgets`: o limite mensal de gastos de uma categoria.

Cada categoria tem no máximo um limite, que vale para todos os meses.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import Owned


class Budget(Owned, Base):
    """Modelo ORM da tabela `budgets`."""

    __tablename__ = "budgets"

    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True, autoincrement=False
    )
    monthly_limit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Budget category_id={self.category_id} monthly_limit={self.monthly_limit}>"
