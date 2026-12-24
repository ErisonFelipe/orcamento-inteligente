"""
Schemas Pydantic do orçamento por categoria.
"""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

BudgetStatus = Literal["no_limit", "ok", "warning", "exceeded"]


class BudgetUpdate(BaseModel):
    """Payload do PUT /budgets/{category_id}."""
    monthly_limit: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class BudgetItem(BaseModel):
    """Situação de uma categoria no mês consultado."""
    category_id: int
    category_name: str
    category_color: str
    monthly_limit: Decimal | None
    spent: Decimal      # já gasto, até hoje
    projected: Decimal  # previsão para o mês inteiro
    status: BudgetStatus
    average: Decimal | None          # média dos últimos meses completos
    suggested_limit: Decimal | None


class BudgetOverview(BaseModel):
    # Os totais consideram só as categorias com limite.
    total_limit: Decimal
    total_spent: Decimal
    total_projected: Decimal
    uncategorized_spent: Decimal
    items: list[BudgetItem]
