"""
Parcelas das dívidas cadastradas no balanço.

Cada dívida com parcela mensal lança as próprias parcelas nas transações, como
uma compra parcelada: "Empréstimo (1/22)". A partir daí, elas contam nas
despesas, no saldo e nas previsões sem regra especial.

A parcela é considerada paga quando a data dela chega. O que falta pagar é o
valor da dívida menos as parcelas pagas.
"""

import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_CEILING, Decimal

from sqlalchemy import case, delete, func, select
from sqlalchemy.orm import Session

from app.models import BalanceItem, Transaction, TransactionType
from app.schemas.balance import BalanceItemWrite

MAX_INSTALLMENTS = 600
ZERO = Decimal(0)


class InvalidScheduleError(Exception):
    """As parcelas pedidas não podem ser lançadas."""


@dataclass(frozen=True)
class Schedule:
    paid: Decimal = ZERO
    paid_count: int = 0
    left_count: int = 0
    next_due: date | None = None


def get_schedules(db: Session, today: date) -> dict[int, Schedule]:
    """Situação das parcelas lançadas, por dívida."""
    is_paid = Transaction.date <= today
    rows = db.execute(
        select(
            Transaction.balance_item_id,
            func.sum(case((is_paid, Transaction.amount), else_=0)),
            func.sum(case((is_paid, 1), else_=0)),
            func.sum(case((is_paid, 0), else_=1)),
            func.min(case((is_paid, None), else_=Transaction.date)),
        )
        .where(Transaction.balance_item_id.isnot(None))
        .group_by(Transaction.balance_item_id)
    )
    return {
        item_id: Schedule(Decimal(paid), paid_count, left_count, next_due)
        for item_id, paid, paid_count, left_count, next_due in rows
    }


def outstanding(item: BalanceItem, schedule: Schedule) -> Decimal:
    return max(ZERO, item.value - schedule.paid)


def _due_date(first: date, months: int, day: int) -> date:
    index = first.year * 12 + first.month - 1 + months
    year, month = index // 12, index % 12 + 1
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def remove_future(db: Session, item: BalanceItem, today: date) -> None:
    db.execute(delete(Transaction).where(Transaction.balance_item_id == item.id, Transaction.date > today))


def save(db: Session, item: BalanceItem, payload: BalanceItemWrite, today: date) -> None:
    """Grava o item e relança as parcelas que faltam. As já pagas não mudam."""
    installment = -payload.monthly_flow
    has_schedule = (
        payload.kind == "liability" and payload.next_due is not None and installment > 0 and payload.value > 0
    )
    count = 0
    if has_schedule:
        if payload.next_due <= today:
            raise InvalidScheduleError("A próxima parcela precisa ter uma data depois de hoje.")
        count = int((payload.value / installment).to_integral_value(ROUND_CEILING))
        if count > MAX_INSTALLMENTS:
            raise InvalidScheduleError("A parcela é pequena demais para essa dívida. Confira os valores.")

    item.kind, item.name, item.monthly_flow = payload.kind, payload.name, payload.monthly_flow
    item.value = payload.value
    db.add(item)
    db.flush()

    schedule = get_schedules(db, today).get(item.id, Schedule())
    # O valor informado é o que falta hoje; o gravado inclui o que já foi pago.
    item.value = payload.value + schedule.paid

    previous = list(db.scalars(
        select(Transaction).where(Transaction.balance_item_id == item.id).order_by(Transaction.date)
    ))
    category_id = previous[-1].category_id if previous else None
    if has_schedule:
        day = payload.next_due.day
        if payload.next_due == schedule.next_due:
            # Quem vence dia 31 aparece com dia 28 em fevereiro, mas continua sendo dia 31.
            day = max(t.date.day for t in previous if t.date > today)
    remove_future(db, item, today)

    total = schedule.paid_count + count
    for i in range(count):
        # A última parcela fica com o que sobrar.
        amount = min(installment, payload.value - installment * i)
        db.add(Transaction(
            description=f"{payload.name} ({schedule.paid_count + i + 1}/{total})",
            amount=amount, type=TransactionType.EXPENSE, category_id=category_id,
            date=_due_date(payload.next_due, i, day), balance_item_id=item.id,
        ))
    db.commit()


def remove(db: Session, item: BalanceItem, today: date) -> None:
    """Exclui a dívida e o que faltava pagar. O que já foi pago continua no histórico."""
    remove_future(db, item, today)
    db.delete(item)
    db.commit()


def settle_all(db: Session, today: date) -> None:
    """Antes de apagar as transações: o que já foi pago deixa de fazer parte da dívida."""
    schedules = get_schedules(db, today)
    for item in db.scalars(select(BalanceItem).where(BalanceItem.id.in_(schedules))):
        item.value = outstanding(item, schedules[item.id])
    db.flush()
