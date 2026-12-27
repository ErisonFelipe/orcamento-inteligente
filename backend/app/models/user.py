"""
Modelo ORM da tabela `users`: quem pode entrar no app.
"""

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class User(Base):
    """Modelo ORM da tabela `users`."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Sempre em minúsculas.
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    # Vazio só na conta que a migração cria para guardar os dados anteriores às
    # contas. A primeira pessoa a se cadastrar assume essa conta.
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
