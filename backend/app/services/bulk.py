"""
Ações em várias transações de uma vez, e como desfazê-las.

Antes de mudar qualquer coisa, a situação anterior é gravada em `undo_batches`.
Desfazer devolve as linhas com o mesmo id, então continuam valendo as ligações
com o extrato importado e com as dívidas do balanço.
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import delete as sql_delete, select
from sqlalchemy.orm import Session, joinedload

from app.models import BalanceItem, Category, ImportedTransaction, Transaction, TransactionType, UndoBatch
from app.schemas.transaction import BulkResult
from app.services import debt
from app.services.projection import SERIES_SUFFIX

KEEP_FOR = timedelta(days=7)
# Abaixo do limite de parâmetros de uma consulta, tanto no PostgreSQL quanto no SQLite.
CHUNK = 5000
COLUMNS = [column.name for column in Transaction.__table__.columns if column.name not in ("user_id", "updated_at")]


def load(db: Session, ids: list[int]) -> list[Transaction]:
    found: list[Transaction] = []
    unique = list(dict.fromkeys(ids))
    for start in range(0, len(unique), CHUNK):
        found += db.scalars(
            select(Transaction).options(joinedload(Transaction.category))
            .where(Transaction.id.in_(unique[start:start + CHUNK]))
        )
    return sorted(found, key=lambda t: (t.date, t.id), reverse=True)


def _dump(transaction: Transaction) -> dict:
    row = {name: getattr(transaction, name) for name in COLUMNS}
    return row | {
        "amount": str(row["amount"]), "type": row["type"].value,
        "date": row["date"].isoformat(), "created_at": row["created_at"].isoformat(),
    }


def _parse(row: dict) -> dict:
    return row | {
        "amount": Decimal(row["amount"]), "type": TransactionType(row["type"]),
        "date": date.fromisoformat(row["date"]), "created_at": datetime.fromisoformat(row["created_at"]),
    }


def _commit(db: Session, count: int, **payload) -> BulkResult:
    """Grava a ação junto com o que é preciso para desfazê-la."""
    if count == 0:
        return BulkResult(count=0, undo_id=None)
    db.execute(sql_delete(UndoBatch).where(UndoBatch.created_at < datetime.now(timezone.utc) - KEEP_FOR))
    batch = UndoBatch(payload=payload)
    db.add(batch)
    db.commit()
    return BulkResult(count=count, undo_id=batch.id)


def _delete(db: Session, rows: list[Transaction], settled: dict[int, str]) -> BulkResult:
    ids = {t.id for t in rows}
    imported = [
        [link.external_id, link.transaction_id]
        for link in db.scalars(select(ImportedTransaction)) if link.transaction_id in ids
    ]
    payload = {"rows": [_dump(t) for t in rows], "imported": imported, "settled": settled}
    for transaction in rows:
        db.delete(transaction)
    return _commit(db, len(rows), **payload)


def delete(db: Session, ids: list[int]) -> BulkResult:
    return _delete(db, load(db, ids), {})


def clear_all(db: Session, today: date) -> BulkResult:
    settled = {item_id: str(schedule.paid) for item_id, schedule in debt.get_schedules(db, today).items()}
    debt.settle_all(db, today)
    return _delete(db, list(db.scalars(select(Transaction))), settled)


def update(db: Session, ids: list[int], changes: dict) -> BulkResult:
    if changes.get("account") == "":
        changes["account"] = None
    rows = [t for t in load(db, ids) if any(getattr(t, name) != value for name, value in changes.items())]
    before = [_dump(t) for t in rows]
    for transaction in rows:
        for name, value in changes.items():
            setattr(transaction, name, value)
    return _commit(db, len(rows), rows=before)


def pay(db: Session, ids: list[int], today: date) -> BulkResult:
    """
    No app, está pago o que tem data até hoje. Pagar adiantado é, portanto,
    trazer o lançamento para hoje, que é quando o dinheiro saiu da conta.
    """
    rows = [t for t in load(db, ids) if t.date > today]
    before = [_dump(t) for t in rows]
    for transaction in rows:
        transaction.date = today
    return _commit(db, len(rows), rows=before)


def _month_key(transaction: Transaction, day: date) -> tuple:
    return transaction.type, " ".join(transaction.description.lower().split()), day.year, day.month


def repeat(db: Session, ids: list[int], months: int, today: date) -> BulkResult:
    """
    Lança a mesma transação nos próximos meses. As cópias não levam "(1/12)",
    porque em despesa isso significa parcelamento e viraria dívida no balanço.

    Não copia o que já se repete (parcelas), o que é transferência entre contas
    próprias, nem para um mês que já tenha o mesmo lançamento.
    """
    existing = {_month_key(t, t.date) for t in db.scalars(select(Transaction))}
    created = []
    for origin in load(db, ids):
        if origin.own_transfer or origin.balance_item_id is not None or SERIES_SUFFIX.search(origin.description):
            continue
        step = max(1, (today.year - origin.date.year) * 12 + today.month - origin.date.month)
        if debt.due_date(origin.date, step, origin.date.day) <= today:
            step += 1
        for offset in range(step, step + months):
            day = debt.due_date(origin.date, offset, origin.date.day)
            key = _month_key(origin, day)
            if key in existing:
                continue
            existing.add(key)
            created.append(Transaction(
                description=origin.description, amount=origin.amount, type=origin.type,
                category_id=origin.category_id, account=origin.account, date=day,
            ))
    db.add_all(created)
    db.flush()
    return _commit(db, len(created), created=[t.id for t in created])


def undo(db: Session, batch_id: int) -> bool:
    batch = db.scalar(select(UndoBatch).where(UndoBatch.id == batch_id).with_for_update())
    if batch is None:
        return False
    payload = batch.payload
    for transaction in load(db, payload.get("created", [])):
        db.delete(transaction)

    categories = set(db.scalars(select(Category.id)))
    items = {item.id: item for item in db.scalars(select(BalanceItem))}
    links = dict(payload.get("imported", []))
    # Se o extrato foi importado de novo depois da exclusão, a linha já voltou.
    reimported = {
        links.pop(link.external_id) for link in db.scalars(select(ImportedTransaction)) if link.external_id in links
    }
    rows = [_parse(row) for row in payload.get("rows", []) if row["id"] not in reimported]
    current = {t.id: t for t in load(db, [row["id"] for row in rows])}
    for row in rows:
        # A categoria ou a dívida podem ter sido excluídas nesse meio-tempo.
        if row["category_id"] not in categories:
            row["category_id"] = None
        if row["balance_item_id"] not in items:
            row["balance_item_id"] = None
        if row["id"] in current:
            for name, value in row.items():
                setattr(current[row["id"]], name, value)
        else:
            db.add(Transaction(**row))
    db.flush()
    db.add_all(ImportedTransaction(external_id=key, transaction_id=id_) for key, id_ in links.items())
    for item_id, paid in payload.get("settled", {}).items():
        if int(item_id) in items:
            items[int(item_id)].value += Decimal(paid)
    db.delete(batch)
    db.commit()
    return True
