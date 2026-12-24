"""
Regras do orçamento por categoria: situação do mês e sugestão de limite.
"""

from collections import defaultdict
from datetime import date
from decimal import ROUND_CEILING, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Budget, Category, Transaction, TransactionType
from app.schemas.budget import BudgetItem, BudgetOverview, BudgetStatus
from app.services.projection import Entry, project

# Parte do limite a partir da qual o alerta aparece.
WARNING_SHARE = Decimal("0.8")
# Corte sugerido nos gastos variáveis. Contas fixas ficam de fora, porque
# ninguém reduz o aluguel em 10% por força de vontade.
SUGGESTED_CUT = Decimal("0.10")
ZERO = Decimal(0)


def _status(limit: Decimal | None, spent: Decimal, projected: Decimal) -> BudgetStatus:
    if limit is None:
        return "no_limit"
    if spent > limit:
        return "exceeded"
    if projected > limit:
        return "warning"
    # Perto do limite só preocupa se ainda se espera gasto. Aluguel já pago no
    # valor exato do limite não é motivo de alerta.
    if spent > limit * WARNING_SHARE and projected > spent:
        return "warning"
    return "ok"


def get_overview(db: Session, month: int, year: int, today: date) -> BudgetOverview:
    rows = db.execute(
        select(
            Transaction.category_id, Transaction.description, Transaction.amount,
            Transaction.type, Transaction.date,
        ).where(Transaction.type == TransactionType.EXPENSE)
    ).all()

    by_category: dict[int | None, list[Entry]] = defaultdict(list)
    for row in rows:
        by_category[row.category_id].append(
            Entry(description=row.description, amount=row.amount, type=row.type, date=row.date)
        )

    # O histórico começa no primeiro gasto de qualquer categoria. Assim, uma
    # compra única no mês passado não parece um gasto de todo mês.
    first_expense = min((row.date for row in rows if row.date <= today), default=today)
    has_closed_month = (first_expense.year, first_expense.month) < (today.year, today.month)
    months_ahead = (year - today.year) * 12 + month - today.month

    limits = dict(db.execute(select(Budget.category_id, Budget.monthly_limit)).all())

    def totals(entries: list[Entry]) -> tuple[Decimal, Decimal]:
        in_month = [e for e in entries if (e.date.year, e.date.month) == (year, month)]
        spent = sum((e.amount for e in in_month if e.date <= today), ZERO)
        return spent, sum((e.amount for e in in_month), ZERO)

    items = []
    for category in db.scalars(select(Category).order_by(Category.name)):
        entries = by_category[category.id]
        spent, projected = totals(entries)
        projection = project(
            entries, today, months=max(0, months_ahead), history_start=first_expense
        )
        if months_ahead == 0:
            projected = projection.current_month.expense
        elif months_ahead > 0:
            projected = projection.months[-1].expense

        average = projection.average_expense if has_closed_month else None
        suggested = None
        if average:
            variable = max(ZERO, average - projection.fixed_expense)
            suggested = (average - variable * SUGGESTED_CUT).to_integral_value(ROUND_CEILING)

        limit = limits.get(category.id)
        items.append(BudgetItem(
            category_id=category.id, category_name=category.name, category_color=category.color,
            monthly_limit=limit, spent=spent, projected=projected,
            status=_status(limit, spent, projected), average=average, suggested_limit=suggested,
        ))

    # O que exige atenção vem primeiro; depois, os maiores gastos.
    order = {"exceeded": 0, "warning": 1, "ok": 2, "no_limit": 3}
    items.sort(key=lambda i: (order[i.status], -i.projected, i.category_name))

    limited = [i for i in items if i.monthly_limit is not None]
    return BudgetOverview(
        total_limit=sum((i.monthly_limit for i in limited), ZERO),
        total_spent=sum((i.spent for i in limited), ZERO),
        total_projected=sum((i.projected for i in limited), ZERO),
        uncategorized_spent=totals(by_category[None])[0],
        items=items,
    )
