"""
Modelo ORM da tabela `undo_batches`.

Cada linha guarda como as transações estavam antes de uma ação em massa ou de
uma exclusão, para que ela possa ser desfeita (veja services/bulk.py).
"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import Owned


class UndoBatch(Owned, Base):
    """Modelo ORM da tabela `undo_batches`."""

    __tablename__ = "undo_batches"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
