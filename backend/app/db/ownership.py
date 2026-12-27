"""
Separação dos dados por usuário.

Todo modelo que herda de `Owned` pertence a uma conta. A sessão do banco sabe
quem está usando o app (`set_current_user`) e, a partir daí:

- toda consulta, alteração ou exclusão enxerga só as linhas dessa conta;
- toda linha nova é gravada em nome dessa conta.

Assim, nenhuma rota precisa se lembrar de filtrar. Sem usuário definido, as
consultas não devolvem nada e as gravações falham.
"""

from sqlalchemy import ForeignKey, event, select
from sqlalchemy.orm import Mapped, ORMExecuteState, Session, mapped_column, with_loader_criteria


class Owned:
    """Mixin dos modelos que pertencem a um usuário."""

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)


class OwnedKey:
    """Como `Owned`, para tabelas em que cada usuário tem a sua própria chave."""

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class UnknownCategoryError(Exception):
    """A transação aponta para uma categoria que não existe nesta conta."""


def set_current_user(db: Session, user_id: int) -> None:
    db.info["user_id"] = user_id


@event.listens_for(Session, "do_orm_execute")
def _only_own_rows(state: ORMExecuteState) -> None:
    user_id = state.session.info.get("user_id")
    state.statement = state.statement.options(*(
        with_loader_criteria(owned, lambda cls: cls.user_id == user_id, include_aliases=True)
        for owned in (Owned, OwnedKey)
    ))


@event.listens_for(Session, "before_flush")
def _assign_owner(session: Session, _context, _instances) -> None:
    from app.models import Category, Transaction

    user_id = session.info.get("user_id")
    for item in session.new:
        if isinstance(item, (Owned, OwnedKey)):
            item.user_id = user_id

    # A chave estrangeira aceitaria a categoria de outra conta.
    used = {
        item.category_id for item in (*session.new, *session.dirty)
        if isinstance(item, Transaction) and item.category_id is not None
    }
    if used - set(session.scalars(select(Category.id).where(Category.id.in_(used)))):
        raise UnknownCategoryError
