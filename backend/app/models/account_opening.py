"""
Modelo ORM da tabela `account_openings`: o saldo que cada conta já tinha antes
do primeiro lançamento importado.

Não é uma transação para não contar como receita nem inflar as médias.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import OwnedKey


class AccountOpening(OwnedKey, Base):
    """Modelo ORM da tabela `account_openings`."""

    __tablename__ = "account_openings"

    # Hash que identifica a conta no extrato (veja services/ofx.py).
    account_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    # Saldo no fim do dia `date`. Negativo se a conta estava no vermelho.
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
