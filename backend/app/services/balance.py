"""
Balanço patrimonial: Ativo - Passivo = Patrimônio líquido.

Receita e despesa explicam a variação: o resultado do mês (receita - despesa)
é quanto o patrimônio cresce ou encolhe.
"""

from collections import defaultdict
from datetime import date
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import (
    AccountOpening, BalanceItem, Investment, InvestmentEvent, InvestmentTransfer,
    Transaction, TransactionType,
)
from app.schemas.balance import BalanceLine, BalanceSheet, Breakeven, Verdict
from app.services import debt
from app.services.projection import ZERO, Entry, project, rest_of_month

# Patrimônio de 25 anos de despesas é a referência usual de independência
# financeira: equivale a retirar 4% dele por ano.
RICH_MONTHS = 25 * 12
COMFORTABLE_MONTHS = 5 * 12
BUILDING_MONTHS = 6

# Com menos histórico que isso, as médias ainda não permitem prever (a tela
# inicial usa o mesmo mínimo para a previsão de 12 meses).
MIN_HISTORY_MONTHS = 2
BREAKEVEN_HORIZON = 30 * 12


def total_invested(db: Session) -> Decimal:
    current = case(
        (Investment.current_value.isnot(None), Investment.current_value), else_=Investment.amount
    )
    return Decimal(db.scalar(select(func.sum(current))) or 0)


def balance_offset(db: Session, until: date | None = None) -> Decimal:
    """
    Parte do saldo em conta que não vem de receitas e despesas: o saldo inicial
    das contas, as transferências entre contas próprias, o que foi investido e o que voltou.
    """
    openings = select(func.sum(AccountOpening.amount))
    transfers = select(
        func.sum(func.coalesce(InvestmentTransfer.amount, Investment.amount))
    ).select_from(Investment).outerjoin(InvestmentTransfer)
    own = select(func.sum(case(
        (Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount
    ))).where(Transaction.own_transfer)
    # Aportes posteriores saem da conta; resgates e proventos entram.
    moves = select(func.sum(case(
        (InvestmentEvent.kind == "contribution", -InvestmentEvent.amount), else_=InvestmentEvent.amount
    ))).where(InvestmentEvent.route == "account")
    if until is not None:
        moves = moves.where(InvestmentEvent.date <= until)
        own = own.where(Transaction.date <= until)
        openings = openings.where(AccountOpening.date <= until)
        transfers = transfers.where(Investment.date <= until)
    total = sum(Decimal(db.scalar(stmt) or 0) for stmt in (openings, own, moves))
    return total - Decimal(db.scalar(transfers) or 0)


def judge(net_worth: Decimal, monthly_expense: Decimal) -> Verdict:
    target = monthly_expense * RICH_MONTHS if monthly_expense > 0 else None
    months = (net_worth / monthly_expense).quantize(Decimal("0.1")) if monthly_expense > 0 else None

    if net_worth < 0:
        level = "negative"
    elif target is None:
        level = "unknown"
    elif net_worth >= target:
        level = "rich"
    elif net_worth >= monthly_expense * COMFORTABLE_MONTHS:
        level = "comfortable"
    elif net_worth >= monthly_expense * BUILDING_MONTHS:
        level = "building"
    else:
        level = "starting"
    return Verdict(level=level, months_covered=months, target=target)


def _is_debt_payment(entry: Entry) -> bool:
    return entry.is_installment or entry.balance_item_id is not None


def find_breakeven(entries: list[Entry], today: date, net_worth: Decimal) -> Breakeven:
    """
    Em quantos meses o patrimônio negativo chega a zero, mantido o ritmo atual.

    O patrimônio muda com o saldo previsto. Pagar uma parcela tira do saldo, mas
    diminui a dívida no mesmo valor, então ela é somada de volta.
    """
    projection = project(entries, today, months=BREAKEVEN_HORIZON)
    if projection.history_months < MIN_HISTORY_MONTHS:
        return Breakeven(has_history=False, months=None)

    paid_by_month: dict[str, Decimal] = defaultdict(Decimal)
    for entry in entries:
        if entry.date > today and _is_debt_payment(entry):
            paid_by_month[f"{entry.date:%Y-%m}"] += entry.amount

    # Sem o ajuste de saldo, a projeção parte de outro valor; só a variação importa.
    start = projection.current_balance
    paid = ZERO
    for count, month in enumerate([projection.current_month, *projection.months]):
        paid += paid_by_month[month.label]
        if net_worth + month.balance - start + paid >= 0:
            return Breakeven(has_history=True, months=count)
    return Breakeven(has_history=True, months=None)


def get_balance(db: Session, entries: list[Entry], today: date) -> BalanceSheet:
    projection = project(entries, today, months=0, balance_offset=balance_offset(db))
    cash = projection.current_balance
    invested = total_invested(db)
    # Compra parcelada é dívida assumida: as parcelas a vencer são passivo. As
    # das dívidas cadastradas ficam de fora, porque a própria dívida já aparece.
    installments = sum(
        (e.amount for e in entries if e.is_installment and e.date > today and e.balance_item_id is None), ZERO
    )

    def automatic(name: str, value: Decimal) -> list[BalanceLine]:
        return [BalanceLine(id=None, name=name, value=value, monthly_flow=ZERO)] if value > 0 else []

    assets = automatic("Saldo em conta", cash) + automatic("Investimentos", invested)
    liabilities = automatic("Saldo negativo em conta", -cash) + automatic("Parcelas a vencer", installments)

    schedules = debt.get_schedules(db, today)
    items = []
    for item in db.scalars(select(BalanceItem).order_by(BalanceItem.value.desc(), BalanceItem.id)):
        schedule = schedules.get(item.id, debt.Schedule())
        value = debt.outstanding(item, schedule)
        paid_off = schedule.paid > 0 and value == 0
        line = BalanceLine(
            id=item.id, name=item.name, value=value, monthly_flow=ZERO if paid_off else item.monthly_flow,
            next_due=schedule.next_due, installments_left=schedule.left_count,
        )
        items.append(line)
        (assets if item.kind == "asset" else liabilities).append(line)

    total_assets = sum((line.value for line in assets), ZERO)
    total_liabilities = sum((line.value for line in liabilities), ZERO)
    net_worth = total_assets - total_liabilities

    return BalanceSheet(
        assets=assets, liabilities=liabilities,
        total_assets=total_assets, total_liabilities=total_liabilities, net_worth=net_worth,
        cash=cash, cash_is_set=db.scalar(select(AccountOpening.account_id).limit(1)) is not None,
        month_income_left=rest_of_month(entries, projection, today).income,
        monthly_income=projection.average_income, monthly_expense=projection.average_expense,
        monthly_result=projection.average_income - projection.average_expense,
        positive_flow=sum((i.monthly_flow for i in items if i.monthly_flow > 0), ZERO),
        negative_flow=-sum((i.monthly_flow for i in items if i.monthly_flow < 0), ZERO),
        verdict=judge(net_worth, projection.average_expense),
        breakeven=find_breakeven(entries, today, net_worth) if net_worth < 0 else None,
    )
