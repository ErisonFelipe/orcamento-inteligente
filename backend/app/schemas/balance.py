"""
Schemas Pydantic do balanço patrimonial.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

BalanceKind = Literal["asset", "liability"]
WealthLevel = Literal["unknown", "negative", "starting", "building", "comfortable", "rich"]


class BalanceItemWrite(BaseModel):
    """Payload para criar ou substituir um bem ou uma dívida."""
    kind: BalanceKind
    name: Annotated[str, Field(min_length=1, max_length=100)]
    value: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
    monthly_flow: Annotated[Decimal, Field(max_digits=12, decimal_places=2)] = Decimal(0)
    # Só para dívidas: a partir desta data, as parcelas entram nas transações.
    next_due: date | None = None


class BalanceLine(BaseModel):
    id: int | None  # None nas linhas calculadas pelo app
    name: str
    value: Decimal
    monthly_flow: Decimal
    next_due: date | None = None  # próxima parcela lançada nas transações
    installments_left: int = 0


class Verdict(BaseModel):
    level: WealthLevel
    months_covered: Decimal | None  # quantos meses de despesa o patrimônio cobre
    target: Decimal | None          # patrimônio a partir do qual se é rico


class Breakeven(BaseModel):
    """Quando um patrimônio negativo chega a zero, se nada mudar."""
    has_history: bool   # sem histórico suficiente, não há estimativa
    months: int | None  # None se não chega a zero no horizonte da previsão


class BalanceSheet(BaseModel):
    assets: list[BalanceLine]
    liabilities: list[BalanceLine]
    total_assets: Decimal
    total_liabilities: Decimal
    net_worth: Decimal

    # Saldo em conta, com sinal, e se ele já foi conferido com o banco: pelo
    # extrato ou digitado pela pessoa.
    cash: Decimal
    cash_is_set: bool
    # Receitas que ainda devem entrar neste mês, lançadas ou esperadas.
    month_income_left: Decimal

    # Médias mensais dos últimos meses completos.
    monthly_income: Decimal
    monthly_expense: Decimal
    monthly_result: Decimal

    # Somas do que os bens e as dívidas cadastrados põem e tiram por mês.
    positive_flow: Decimal
    negative_flow: Decimal

    verdict: Verdict
    breakeven: Breakeven | None  # só com patrimônio negativo
