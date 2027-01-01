from collections import defaultdict
from datetime import date
from decimal import Decimal
from sqlalchemy import ColumnElement, and_, case, false, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.schemas.transaction import TransactionCreate, TransactionFilters, TransactionUpdate
from app.services.description import payment_method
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


def _conditions(db: Session, filters: TransactionFilters, today: date) -> list[ColumnElement[bool]]:
    found: list[ColumnElement[bool]] = []
    if filters.type is not None:
        found.append(Transaction.type == filters.type)
    if filters.date_from is not None:
        found.append(Transaction.date >= filters.date_from)
    if filters.date_to is not None:
        found.append(Transaction.date <= filters.date_to)
    if filters.status is not None:
        found.append(Transaction.date <= today if filters.status == "paid" else Transaction.date > today)
    if filters.amount_min is not None:
        found.append(Transaction.amount >= filters.amount_min)
    if filters.amount_max is not None:
        found.append(Transaction.amount <= filters.amount_max)
    if filters.q and filters.q.strip():
        found.append(Transaction.description.icontains(filters.q.strip(), autoescape=True))
    if filters.category:
        found.append(or_(*(_category_filter(db, name) for name in filters.category)))
    if filters.category_not:
        hidden = or_(*(_category_filter(db, name) for name in filters.category_not))
        # Sem categoria, a comparação dá NULL, que não pode esconder a linha.
        found.append(~func.coalesce(hidden, false()))
    if filters.account:
        names = [name for name in filters.account if name]
        matches = Transaction.account.in_(names)
        found.append(or_(matches, Transaction.account.is_(None)) if "" in filters.account else matches)
    if filters.series is not None:
        origin = get(db, filters.series)
        found.append(Transaction.id.in_([row.id for row in get_installments(db, [origin])[origin.id]] if origin else []))
    if filters.payment:
        # A forma de pagamento é lida da descrição, então a busca é feita aqui.
        rows = db.execute(select(Transaction.id, Transaction.description).where(*found))
        found.append(Transaction.id.in_([row.id for row in rows if payment_method(row.description) in filters.payment]))
    return found


ORDERS = {
    "date_desc": (Transaction.date.desc(), Transaction.id.desc()),
    "date_asc": (Transaction.date, Transaction.id),
    "amount_desc": (Transaction.amount.desc(), Transaction.date.desc(), Transaction.id.desc()),
    "amount_asc": (Transaction.amount, Transaction.date.desc(), Transaction.id.desc()),
    "category": (Category.name.is_(None), func.lower(Category.name), Transaction.date.desc(), Transaction.id.desc()),
    "description": (func.lower(Transaction.description), Transaction.date.desc(), Transaction.id.desc()),
}


def get_multi(
    db: Session, filters: TransactionFilters, today: date,
    *, skip: int = 0, limit: int = 50, sort: str = "date_desc",
) -> list[Transaction]:
    stmt = (
        select(Transaction).options(joinedload(Transaction.category))
        .where(*_conditions(db, filters, today)).order_by(*ORDERS[sort]).offset(skip).limit(limit)
    )
    if sort == "category":
        stmt = stmt.outerjoin(Category, Category.id == Transaction.category_id)
    return list(db.scalars(stmt).unique())


def get_ids(db: Session, filters: TransactionFilters, today: date) -> list[int]:
    return list(db.scalars(
        select(Transaction.id).where(*_conditions(db, filters, today)).order_by(*ORDERS["date_desc"])
    ))


def get_totals(
    db: Session, filters: TransactionFilters, today: date, days: set[date]
) -> tuple[int, Decimal, Decimal, dict[date, Decimal]]:
    """Quantidade, receitas, despesas e o resultado de cada um dos dias pedidos."""
    conditions = _conditions(db, filters, today)
    count = db.scalar(select(func.count(Transaction.id)).where(*conditions)) or 0

    # Dinheiro entre contas próprias aparece na lista, mas não soma.
    counted = [*conditions, ~Transaction.own_transfer]
    totals = {
        type_: Decimal(total) for type_, total in db.execute(
            select(Transaction.type, func.sum(Transaction.amount)).where(*counted).group_by(Transaction.type)
        )
    }
    signed = case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount)
    by_day = dict.fromkeys(days, Decimal(0))
    for day, total in db.execute(
        select(Transaction.date, func.sum(signed)).where(*counted, Transaction.date.in_(days)).group_by(Transaction.date)
    ):
        by_day[day] = Decimal(total)
    return count, totals.get(TransactionType.INCOME, Decimal(0)), totals.get(TransactionType.EXPENSE, Decimal(0)), by_day


def get_accounts(db: Session) -> list[str]:
    stmt = select(Transaction.account).where(Transaction.account.isnot(None)).distinct()
    return sorted(db.scalars(stmt), key=str.lower)


def _series_key(row) -> tuple:
    """
    O que as parcelas da mesma compra têm em comum: a dívida do balanço ou, nas
    outras, o instante em que foram gravadas e a descrição sem o "3/12".
    """
    if row.balance_item_id is not None:
        return ("debt", row.balance_item_id)
    name, _, count = row.description.rstrip().rpartition("/")
    return ("series", row.created_at, row.type, name.rpartition("(")[0].rstrip(), count)


def get_installments(db: Session, items: list[Transaction]) -> dict[int, list]:
    """Para cada transação, as parcelas ou repetições da mesma série, inclusive ela, por data."""
    wanted = [t for t in items if t.balance_item_id is not None or SERIES_SUFFIX.search(t.description)]
    found: dict[tuple, list] = defaultdict(list)
    if wanted:
        # O instante é comparado dentro do banco, para não perder precisão na ida e volta.
        instants = select(Transaction.created_at).where(Transaction.id.in_([t.id for t in wanted]))
        rows = db.execute(select(
            Transaction.id, Transaction.description, Transaction.type, Transaction.amount, Transaction.date,
            Transaction.created_at, Transaction.balance_item_id,
        ).where(or_(
            Transaction.balance_item_id.in_({t.balance_item_id for t in wanted} - {None}),
            and_(Transaction.balance_item_id.is_(None), Transaction.created_at.in_(instants)),
        )).order_by(Transaction.date, Transaction.id))
        for row in rows:
            if row.balance_item_id is not None or SERIES_SUFFIX.search(row.description):
                found[_series_key(row)].append(row)
    groups = {row.id: rows for rows in found.values() for row in rows}
    return {t.id: groups.get(t.id, [t]) for t in items}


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
    inclusive ele, por data. Parcela de dívida fica de fora: quem cuida dela é
    o balanço.
    """
    if db_obj.balance_item_id is not None:
        return [db_obj]
    ids = [row.id for row in get_installments(db, [db_obj])[db_obj.id]]
    return list(db.scalars(
        select(Transaction).where(Transaction.id.in_(ids)).order_by(Transaction.date, Transaction.id)
    ))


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
