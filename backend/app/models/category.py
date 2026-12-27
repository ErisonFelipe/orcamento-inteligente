"""
Modelo ORM da tabela `categories`.

Representa uma categoria financeira (ex.: Alimentação, Transporte).
Cada transação aponta para uma categoria via Foreign Key (opcional).

Decisões:
- `name` não se repete na mesma conta; contas diferentes podem usar o mesmo nome.
- `color` armazena um código HEX (ex.: "#FF0000") para exibir no frontend.
- Relacionamento 1:N com `Transaction` — uma categoria tem várias transações.
"""

from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.ownership import Owned


class Category(Owned, Base):
    """Modelo ORM da tabela `categories`."""

    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_categories_user_id_name"),)

    # --- Identificação ---
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str] = mapped_column(String(20), nullable=False, default="#6366f1") # Indigo padrão

    # --- Auditoria ---
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # --- Relacionamentos ---
    # Uma categoria tem várias transações. O `back_populates` liga os dois lados.
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="category",
        passive_deletes=True, # Respeita o ON DELETE SET NULL do banco
    )

    def __repr__(self) -> str:
        return f"<Category id={self.id} name='{self.name}'>"