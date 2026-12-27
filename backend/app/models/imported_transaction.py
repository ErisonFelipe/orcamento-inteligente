"""
Modelo ORM da tabela `imported_transactions`.

Liga uma transação ao lançamento do extrato que a originou, para o mesmo
lançamento não entrar duas vezes. Fica em tabela própria para não alterar a
tabela `transactions`, que já tem dados.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import OwnedKey


class ImportedTransaction(OwnedKey, Base):
    """Modelo ORM da tabela `imported_transactions`."""

    __tablename__ = "imported_transactions"

    # Hash que identifica o lançamento no extrato (veja services/ofx.py).
    external_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # CASCADE: ao excluir a transação, o lançamento pode ser importado de novo.
    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
