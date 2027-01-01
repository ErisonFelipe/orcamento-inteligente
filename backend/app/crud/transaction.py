from datetime import date
from decimal import Decimal
from sqlalchemy import ColumnElement, and_, func, select, case
from sqlalchemy.orm import Session, joinedload

from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.services.projection import SERIES_SUFFIX

def create(db: Session, obj_in: TransactionCreate) -> Transaction:
    dados = obj_in.model_dump()
    db_obj = Transaction(**dados)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    # Recarrega com o relacionamento para devolver a categoria no JSON
    return get(db, db_obj.id) # type: ignore


def get(db: Session, transaction_id: int) -> Transaction | None:
    # joinedload traz a categoria junto na mesma query
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.category))
        .where(Transaction.id == transaction_id)
    )
    return db.scalars(stmt).first()


UNCATEGORIZED = "sem categoria"


def _category_filter(db: Session, text: str) -> ColumnElement[bool]:
    """
    O nome completo de uma categoria traz só ela: "Casa" não inclui "Casamento".
    Qualquer outro texto procura em parte do nome.
    """
    exact = db.scalars(select(Category.id).where(func.lower(Category.name) == text.lower())).all()
    if exact:
        return Transaction.category_id.in_(exact)
    if text.lower() == UNCATEGORIZED:
        # Transferência entre contas próprias não precisa de categoria.
        return and_(Transaction.category_id.is_(None), ~Transaction.own_transfer)
    partial = db.scalars(select(Category.id).where(Category.name.ilike(f"%{text}%"))).all()
    return Transaction.category_id.in_(partial)


def get_multi(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 50,
    type: TransactionType | None = None,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> tuple[list[Transaction], int, Decimal, Decimal]:
    
    # 1. Query Base para os itens (com joinedload)
    items_query = select(Transaction).options(joinedload(Transaction.category))
    
    if type is not None:
        items_query = items_query.where(Transaction.type == type)
    if date_from is not None:
        items_query = items_query.where(Transaction.date >= date_from)
    if date_to is not None:
        items_query = items_query.where(Transaction.date <= date_to)
    if category is not None:
        in_category = _category_filter(db, category)
        items_query = items_query.where(in_category)

    # 2. Contagem total
    total = db.scalar(select(func.count()).select_from(items_query.subquery())) or 0

    # 3. Query separada para os totais (segura contra bugs de subquery)
    income_query = select(func.sum(Transaction.amount)).where(Transaction.type == TransactionType.INCOME, ~Transaction.own_transfer)
    expense_query = select(func.sum(Transaction.amount)).where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)

    # Aplica os mesmos filtros de data e categoria
    if date_from is not None:
        income_query = income_query.where(Transaction.date >= date_from)
        expense_query = expense_query.where(Transaction.date >= date_from)
    if date_to is not None:
        income_query = income_query.where(Transaction.date <= date_to)
        expense_query = expense_query.where(Transaction.date <= date_to)
    if category is not None:
        income_query = income_query.where(in_category)
        expense_query = expense_query.where(in_category)

    # Se o usuário filtrou por tipo, a soma do outro tipo é zero
    total_income = Decimal(0)
    total_expense = Decimal(0)

    if type == TransactionType.EXPENSE:
        total_expense = db.scalar(expense_query) or Decimal(0)
    elif type == TransactionType.INCOME:
        total_income = db.scalar(income_query) or Decimal(0)
    else:
        total_income = db.scalar(income_query) or Decimal(0)
        total_expense = db.scalar(expense_query) or Decimal(0)

    # 4. Paginação e ordenação dos itens
    items_query = items_query.order_by(Transaction.date.desc(), Transaction.id.desc()).offset(skip).limit(limit)
    items = list(db.scalars(items_query).unique().all())

    return items, total, total_income, total_expense

def update(db: Session, db_obj: Transaction, obj_in: TransactionUpdate) -> Transaction:
    dados = obj_in.model_dump(exclude_unset=True)
    for campo, valor in dados.items():
        setattr(db_obj, campo, valor)

    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return get(db, db_obj.id) # type: ignore


def get_series(db: Session, db_obj: Transaction) -> list[Transaction]:
    """
    Os lançamentos criados junto com este por parcelamento ou repetição,
    inclusive ele, por data.

    Todos foram gravados no mesmo instante e só diferem no "(3/12)" da
    descrição. Parcela de dívida fica de fora: quem cuida dela é o balanço.
    """
    suffix = SERIES_SUFFIX.search(db_obj.description)
    if not suffix or db_obj.balance_item_id is not None:
        return [db_obj]

    def key(description: str) -> tuple[str, str]:
        name, _, count = description.rstrip().rpartition("/")
        return name.rpartition("(")[0].rstrip(), count

    # O instante é comparado dentro do banco, para não perder precisão na ida e volta.
    created_at = select(Transaction.created_at).where(Transaction.id == db_obj.id).scalar_subquery()
    stmt = select(Transaction).where(
        Transaction.created_at == created_at,
        Transaction.type == db_obj.type,
        Transaction.balance_item_id.is_(None),
    ).order_by(Transaction.date, Transaction.id)
    return [
        tx for tx in db.scalars(stmt)
        if SERIES_SUFFIX.search(tx.description) and key(tx.description) == key(db_obj.description)
    ]


def delete(db: Session, db_objs: list[Transaction]) -> None:
    for db_obj in db_objs:
        db.delete(db_obj)
    db.commit()
    
def create_bulk(db: Session, obj_in: list[TransactionCreate]) -> list[Transaction]:
    """
    Insere várias transações de uma vez (Bulk Insert).
    Muito mais rápido que fazer N chamadas de `create`.
    """
    db_objs = [Transaction(**item.model_dump()) for item in obj_in]
    db.add_all(db_objs)
    db.commit()
    
    for obj in db_objs:
        db.refresh(obj)
        
    return db_objs

def clear_all(db: Session) -> None:
    """Deleta todas as transações da conta."""
    db.query(Transaction).delete()
    db.commit()