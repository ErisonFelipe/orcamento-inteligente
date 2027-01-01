"""
Resumo de uma compra parcelada, dívida ou renda repetida, para mostrar junto de
cada parcela.
"""

import re
from datetime import date
from decimal import Decimal

from app.schemas.transaction import Installment

NUMBER = re.compile(r"\((\d+)/(\d+)\)\s*$")
ZERO = Decimal(0)


def summarize_installments(transaction, series: list, today: date) -> Installment | None:
    """A parcela é considerada paga quando a data dela chega, como no resto do app."""
    match = NUMBER.search(transaction.description)
    if not match:
        return None
    paid = [row for row in series if row.date <= today]
    total = sum((row.amount for row in series), ZERO)
    paid_total = sum((row.amount for row in paid), ZERO)
    return Installment(
        number=int(match[1]), count=int(match[2]), launched=len(series), paid_count=len(paid),
        total=total, paid=paid_total, remaining=total - paid_total,
        next_due=min((row.date for row in series if row.date > today), default=None),
        last_due=max(row.date for row in series),
    )
