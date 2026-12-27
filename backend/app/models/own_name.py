"""
Modelo ORM da tabela `own_names`: os nomes com que o dono das contas aparece
nos extratos.

Uma transação que cita um desses nomes é dinheiro trocando de conta. Ela mexe no
saldo, mas não é receita nem despesa.
"""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.ownership import OwnedKey


class OwnName(OwnedKey, Base):
    """Modelo ORM da tabela `own_names`."""

    __tablename__ = "own_names"

    # Sempre em minúsculas, só com letras e espaços.
    name: Mapped[str] = mapped_column(String(100), primary_key=True)
