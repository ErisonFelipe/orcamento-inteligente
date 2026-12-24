"""
Simulador: compara a previsão atual com um cenário "e se...?".

Todos os efeitos começam no próximo mês. O mês atual não muda.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Category
from app.schemas.simulation import (
    CutSuggestion, Purchase, SimulationMonth, SimulationRequest, SimulationResponse,
)
from app.services.balance import transferred_to_investments
from app.services.budget import first_expense_date, load_expenses_by_category
from app.services.projection import CENT, ZERO, Entry, project

SUGGESTED_PERCENT = 20
MAX_SUGGESTIONS = 3


def installment_amount(purchase: Purchase) -> Decimal:
    """Valor da parcela pela Tabela Price; sem juros, é a divisão simples."""
    financed = purchase.price - purchase.down_payment
    rate = purchase.monthly_interest / 100
    if rate == 0:
        amount = financed / purchase.installments
    else:
        amount = financed * rate / (1 - (1 + rate) ** -purchase.installments)
    return amount.quantize(CENT)


def _purchase_costs(purchase: Purchase, months: int) -> list[Decimal]:
    """Entrada no próximo mês e primeira parcela no mês seguinte a ele."""
    amount = installment_amount(purchase)
    return [
        purchase.monthly_cost
        + (purchase.down_payment if index == 0 else ZERO)
        + (amount if 1 <= index <= purchase.installments else ZERO)
        for index in range(months)
    ]


def _reducible_expenses(entries: list[Entry], first_expense: date, today: date, months: int) -> list[Decimal]:
    """Previsão mensal de uma categoria sem as parcelas, que já estão contratadas."""
    projection = project(
        [e for e in entries if not e.is_installment], today,
        months=months, history_start=first_expense,
    )
    return [m.expense for m in projection.months]


def simulate(db: Session, entries: list[Entry], request: SimulationRequest, today: date) -> SimulationResponse:
    invested = transferred_to_investments(db)
    current = project(entries, today, months=request.months, invested=invested)
    scenario = project(
        entries, today, months=request.months, simulated_income=request.income, invested=invested
    )

    savings = [ZERO] * request.months
    if request.cuts:
        by_category = load_expenses_by_category(db)
        first_expense = first_expense_date(by_category, today)
        for cut in request.cuts:
            base = _reducible_expenses(by_category[cut.category_id], first_expense, today, request.months)
            savings = [s + (b * cut.percent / 100).quantize(CENT) for s, b in zip(savings, base)]

    costs = _purchase_costs(request.purchase, request.months) if request.purchase else [ZERO] * request.months

    months = []
    accumulated = ZERO
    for now, simulated, saving, cost in zip(current.months, scenario.months, savings, costs):
        accumulated += saving - cost
        months.append(SimulationMonth(
            month=now.label, current_balance=now.balance,
            simulated_balance=simulated.balance + accumulated,
        ))

    lowest = min(months, key=lambda m: m.simulated_balance)
    amount = interest = None
    if request.purchase:
        amount = installment_amount(request.purchase)
        if request.purchase.monthly_interest:
            financed = request.purchase.price - request.purchase.down_payment
            interest = amount * request.purchase.installments - financed
        else:
            interest = ZERO

    return SimulationResponse(
        months=months,
        final_difference=months[-1].simulated_balance - months[-1].current_balance,
        cuts_savings=sum(savings, ZERO),
        installment_amount=amount,
        total_interest=interest,
        lowest_balance=lowest.simulated_balance,
        lowest_balance_month=lowest.month,
        first_negative_month=next((m.month for m in months if m.simulated_balance < 0), None),
    )


def suggest_cuts(db: Session, today: date) -> list[CutSuggestion]:
    """Categorias em que cortar rende mais, ignorando as que são quase só contas fixas."""
    by_category = load_expenses_by_category(db)
    first_expense = first_expense_date(by_category, today)

    suggestions = []
    for category in db.query(Category):
        entries = by_category[category.id]
        projection = project(entries, today, months=0, history_start=first_expense)
        average = projection.average_expense
        if average <= 0 or projection.fixed_expense > average / 2:
            continue
        base = _reducible_expenses(entries, first_expense, today, 12)
        savings = sum(((b * SUGGESTED_PERCENT / 100).quantize(CENT) for b in base), ZERO)
        suggestions.append(CutSuggestion(
            category_id=category.id, category_name=category.name, category_color=category.color,
            monthly_average=average, percent=SUGGESTED_PERCENT, yearly_savings=savings,
        ))

    suggestions.sort(key=lambda s: -s.yearly_savings)
    return suggestions[:MAX_SUGGESTIONS]
