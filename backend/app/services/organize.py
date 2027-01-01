"""
Organização das transações importadas: nomes do dono das contas, categorias em
grupo e correção do saldo.
"""

import hashlib
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import AccountOpening, OwnName, Transaction, TransactionType
from app.schemas.organize import OrganizeOverview, OwnNameItem, UncategorizedGroup
from app.services.projection import SERIES_SUFFIX

# O ajuste de saldo é gravado como o saldo inicial de uma conta à parte.
ADJUSTMENT_ID = hashlib.sha256(b"ajuste").hexdigest()


def get_overview(db: Session) -> OrganizeOverview:
    grouped: dict[tuple[TransactionType, str], list[Transaction]] = defaultdict(list)
    pending = select(Transaction).where(Transaction.category_id.is_(None), ~Transaction.own_transfer)
    for transaction in db.scalars(pending.order_by(Transaction.date.desc())):
        # As parcelas de uma compra são o mesmo grupo.
        title = SERIES_SUFFIX.sub("", transaction.title)
        grouped[transaction.type, title.lower()].append(transaction)

    groups = [
        UncategorizedGroup(
            title=SERIES_SUFFIX.sub("", items[0].title), detail=items[0].detail, type=type_, count=len(items),
            total=sum((t.amount for t in items), Decimal(0)), transaction_ids=[t.id for t in items],
        )
        for (type_, _), items in grouped.items()
    ]
    # Os maiores valores primeiro: poucos grupos costumam explicar quase tudo.
    groups.sort(key=lambda g: -g.total)

    names = db.execute(
        select(OwnName.name, func.count(Transaction.id))
        .outerjoin(Transaction, func.lower(Transaction.description).contains(OwnName.name))
        .group_by(OwnName.name).order_by(OwnName.name)
    )
    return OrganizeOverview(
        own_names=[OwnNameItem(name=name, transactions=count) for name, count in names], groups=groups,
    )


def categorize(db: Session, transaction_ids: list[int], category_id: int) -> None:
    db.execute(
        update(Transaction).where(Transaction.id.in_(transaction_ids)).values(category_id=category_id)
    )
    db.commit()


def set_cash(db: Session, target: Decimal, current: Decimal, today: date) -> None:
    """Grava a diferença entre o saldo real e o calculado, sem criar receita nem despesa."""
    adjustment = db.scalar(select(AccountOpening).where(AccountOpening.account_id == ADJUSTMENT_ID))
    difference = target - current
    if adjustment:
        adjustment.amount += difference
    else:
        # Mesmo sem diferença, fica registrado que o saldo foi conferido.
        first = db.scalar(select(func.min(Transaction.date)))
        db.add(AccountOpening(
            account_id=ADJUSTMENT_ID, label="Ajuste de saldo", amount=difference,
            date=min(first or today, today) - timedelta(days=1),
        ))
    db.commit()
