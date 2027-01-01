"""
Motor de projeção financeira.

Todas as telas de previsão (fechamento do mês, fluxo de caixa, 12 meses,
simulação de renda e patrimônio) usam este módulo, para mostrarem os mesmos
números. Ele não acessa o banco: recebe os lançamentos e a data de hoje.

Como um mês futuro é calculado:

1. Entra tudo o que já está lançado para aquele mês.
2. Entram os "hábitos": a média, por descrição, dos últimos 3 meses completos.
   Se a mesma conta já está lançada no mês, ela não entra de novo.

Lançamentos em série têm o sufixo "(3/12)", criado pelo formulário:

- Despesa em série é parcelamento. Só existe enquanto houver parcela lançada,
  então nunca vira hábito.
- Receita em série é renda recorrente. Depois da última repetição lançada,
  supomos que ela continua.
"""

import calendar
import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.models.transaction import TransactionType

HISTORY_MONTHS = 3
# Histórico que começa depois deste dia deixa o primeiro mês incompleto.
PARTIAL_MONTH_DAY = 7
ZERO = Decimal(0)
CENT = Decimal("0.01")
SERIES_SUFFIX = re.compile(r"\s*\(\d+/\d+\)\s*$")

INCOME = TransactionType.INCOME
EXPENSE = TransactionType.EXPENSE


@dataclass(frozen=True)
class Entry:
    """O mínimo de uma transação necessário para projetar."""

    description: str
    amount: Decimal
    type: TransactionType
    date: date
    # Dívida do balanço a que a parcela pertence, se houver.
    balance_item_id: int | None = None

    @property
    def is_installment(self) -> bool:
        return self.type == EXPENSE and bool(SERIES_SUFFIX.search(self.description))

    @property
    def key(self) -> tuple[TransactionType, str]:
        """Identifica a mesma conta em meses diferentes."""
        name = self.description
        if self.type == INCOME:
            name = SERIES_SUFFIX.sub("", name)
        return self.type, " ".join(name.lower().split())


@dataclass(frozen=True)
class Habit:
    per_month: Decimal
    # True para contas que caem uma vez por mês (aluguel, salário).
    # False para gastos espalhados ou esporádicos (mercado, presente).
    once_a_month: bool


@dataclass(frozen=True)
class MonthForecast:
    year: int
    month: int
    income: Decimal
    expense: Decimal
    balance: Decimal

    @property
    def label(self) -> str:
        return f"{self.year}-{self.month:02d}"


@dataclass(frozen=True)
class Projection:
    current_balance: Decimal
    average_income: Decimal
    average_expense: Decimal
    # Parte da média que é conta mensal ou parcela, difícil de cortar.
    fixed_expense: Decimal
    # Meses completos usados nas médias. Zero se só há o mês atual.
    history_months: int
    # Mês atual inteiro: realizado + lançado + o que ainda é esperado.
    current_month: MonthForecast
    # Meses seguintes ao atual.
    months: list[MonthForecast]


def _month_index(day: date) -> int:
    return day.year * 12 + day.month - 1


def _total(entries: Iterable[Entry], type_: TransactionType) -> Decimal:
    return sum((e.amount for e in entries if e.type == type_), ZERO)


@dataclass(frozen=True)
class Totals:
    income: Decimal
    expense: Decimal


def totals(entries: Iterable[Entry], start: date, end: date) -> Totals:
    """Receitas e despesas de `start` a `end`, com os dois dias incluídos."""
    period = [e for e in entries if start <= e.date <= end]
    return Totals(income=_total(period, INCOME), expense=_total(period, EXPENSE))


def rest_of_month(entries: list[Entry], projection: Projection, today: date) -> Totals:
    """
    O que ainda deve entrar e sair depois de hoje, até o fim do mês.

    Sem nenhum mês completo no histórico, vale só o que já está lançado: uma
    estimativa a partir de poucos dias seria chute.
    """
    last_day = today.replace(day=calendar.monthrange(today.year, today.month)[1])
    if projection.history_months == 0:
        return totals(entries, today + timedelta(days=1), last_day)
    done = totals(entries, today.replace(day=1), today)
    month = projection.current_month
    return Totals(income=month.income - done.income, expense=month.expense - done.expense)


def _build_habits(
    past: list[Entry], today: date, history_start: date | None
) -> tuple[dict[tuple[TransactionType, str], Habit], Decimal, Decimal, Decimal, int]:
    """Devolve os hábitos, as médias mensais (receita, despesa, despesa fixa) e os meses usados."""
    if not past:
        return {}, ZERO, ZERO, ZERO, 0

    current = _month_index(today)
    beginning = history_start or min(e.date for e in past)
    first = _month_index(beginning)
    # Um extrato que começa no meio do mês mostra só parte dele. Se houver outro
    # mês completo, esse pedaço distorceria a média.
    if beginning.day > PARTIAL_MONTH_DAY and first < current - 1:
        first += 1
    start = max(first, current - HISTORY_MONTHS)

    # Sem nenhum mês completo no histórico, o mês atual é tudo o que temos.
    only_current = start == current
    if only_current:
        window, n_months = past, 1
    else:
        window = [e for e in past if start <= _month_index(e.date) < current]
        n_months = current - start

    seen_this_month = {e.key for e in past if _month_index(e.date) == current}
    grouped: dict[tuple[TransactionType, str], list[Entry]] = defaultdict(list)
    for entry in window:
        if not entry.is_installment:
            grouped[entry.key].append(entry)

    habits = {}
    for key, entries in grouped.items():
        total = sum((e.amount for e in entries), ZERO)
        months = {_month_index(e.date) for e in entries}
        still_active = (current - 1) in months or key in seen_this_month
        once_a_month = (
            len(entries) == len(months)
            and len(months) >= min(2, n_months)
            and still_active
        )
        if once_a_month:
            # Conta que começou há 2 meses vale o valor cheio, não 2/3 dele.
            per_month = total / len(entries)
        elif only_current:
            days = calendar.monthrange(today.year, today.month)[1]
            per_month = total / today.day * days
        else:
            per_month = total / n_months
        habits[key] = Habit(per_month=per_month, once_a_month=once_a_month)

    installments = _total((e for e in window if e.is_installment), EXPENSE) / n_months
    fixed = installments + sum(
        (h.per_month for key, h in habits.items() if key[0] == EXPENSE and h.once_a_month), ZERO
    )
    return (
        habits,
        _total(window, INCOME) / n_months,
        _total(window, EXPENSE) / n_months,
        fixed,
        0 if only_current else n_months,
    )


def _expected_beyond_records(
    habits: dict[tuple[TransactionType, str], Habit],
    type_: TransactionType,
    recorded: list[Entry],
    scheduled: list[Entry],
    fraction: Decimal,
) -> Decimal:
    """
    Quanto ainda se espera de um tipo além do que está lançado no mês.

    `recorded` são todos os lançamentos do mês; `scheduled`, só os futuros.
    `fraction` é a parte do mês que falta (1 para um mês inteiro).
    """
    if fraction == 0:
        return ZERO

    recorded_keys = {e.key for e in recorded}
    scheduled_by_key: dict[tuple[TransactionType, str], Decimal] = defaultdict(Decimal)
    for entry in scheduled:
        scheduled_by_key[entry.key] += entry.amount

    expected = ZERO
    for key, habit in habits.items():
        if key[0] != type_:
            continue
        if habit.once_a_month:
            if key not in recorded_keys:
                expected += habit.per_month
        else:
            expected += max(ZERO, habit.per_month * fraction - scheduled_by_key[key])
    return expected


def project(
    entries: Iterable[Entry],
    today: date,
    months: int = 12,
    simulated_income: Decimal | None = None,
    history_start: date | None = None,
    balance_offset: Decimal = ZERO,
) -> Projection:
    """
    Projeta o mês atual e os `months` seguintes.

    Com `simulated_income`, esse valor substitui toda a renda habitual ou
    recorrente a partir do próximo mês. Receitas avulsas já lançadas (uma
    restituição, por exemplo) continuam valendo.

    `history_start` informa desde quando há registros, para quando `entries` é
    só uma parte deles (uma categoria, por exemplo).

    `balance_offset` é a parte do saldo que não vem de transações, como o
    saldo inicial das contas. Não entra nas médias.
    """
    entries = list(entries)
    past = [e for e in entries if e.date <= today]
    by_month: dict[int, list[Entry]] = defaultdict(list)
    for entry in entries:
        by_month[_month_index(entry.date)].append(entry)

    habits, average_income, average_expense, fixed_expense, history_months = _build_habits(
        past, today, history_start
    )
    current_balance = _total(past, INCOME) - _total(past, EXPENSE) + balance_offset

    # --- Mês atual ---
    current = _month_index(today)
    recorded = by_month[current]
    scheduled = [e for e in recorded if e.date > today]
    days = calendar.monthrange(today.year, today.month)[1]
    fraction = Decimal(days - today.day) / days
    extra_income = _expected_beyond_records(habits, INCOME, recorded, scheduled, fraction)
    extra_expense = _expected_beyond_records(habits, EXPENSE, recorded, scheduled, fraction)

    balance = (
        current_balance
        + _total(scheduled, INCOME) + extra_income
        - _total(scheduled, EXPENSE) - extra_expense
    )
    current_month = MonthForecast(
        year=today.year,
        month=today.month,
        income=(_total(recorded, INCOME) + extra_income).quantize(CENT),
        expense=(_total(recorded, EXPENSE) + extra_expense).quantize(CENT),
        balance=balance.quantize(CENT),
    )

    # --- Meses seguintes ---
    result = []
    full_month = Decimal(1)
    for index in range(current + 1, current + 1 + months):
        records = by_month[index]
        expense = _total(records, EXPENSE) + _expected_beyond_records(
            habits, EXPENSE, records, records, full_month
        )
        if simulated_income is None:
            income = _total(records, INCOME) + _expected_beyond_records(
                habits, INCOME, records, records, full_month
            )
        else:
            one_off = [
                e for e in records
                if e.key not in habits and not SERIES_SUFFIX.search(e.description)
            ]
            income = simulated_income + _total(one_off, INCOME)

        balance += income - expense
        result.append(
            MonthForecast(
                year=index // 12,
                month=index % 12 + 1,
                income=income.quantize(CENT),
                expense=expense.quantize(CENT),
                balance=balance.quantize(CENT),
            )
        )

    return Projection(
        current_balance=current_balance,
        average_income=average_income.quantize(CENT),
        average_expense=average_expense.quantize(CENT),
        fixed_expense=fixed_expense.quantize(CENT),
        history_months=history_months,
        current_month=current_month,
        months=result,
    )
