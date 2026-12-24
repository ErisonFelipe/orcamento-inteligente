"""
Schemas Pydantic do simulador ("e se...?").
"""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, model_validator

Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class CategoryCut(BaseModel):
    category_id: int
    percent: Annotated[Decimal, Field(gt=0, le=100)]


class Purchase(BaseModel):
    """Compra parcelada ou financiada (parcelas iguais, Tabela Price)."""
    price: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
    down_payment: Money = Decimal(0)
    installments: Annotated[int, Field(ge=1, le=480)] = 1
    monthly_interest: Annotated[Decimal, Field(ge=0, le=30)] = Decimal(0)  # % ao mês
    monthly_cost: Money = Decimal(0)  # gasto que vem junto: seguro, combustível...

    @model_validator(mode="after")
    def check_down_payment(self):
        if self.down_payment > self.price:
            raise ValueError("A entrada não pode ser maior que o preço.")
        return self


class SimulationRequest(BaseModel):
    months: Annotated[int, Field(ge=1, le=60)] = 12
    income: Money | None = None
    cuts: list[CategoryCut] = []
    purchase: Purchase | None = None

    @model_validator(mode="after")
    def check_repeated_categories(self):
        ids = [cut.category_id for cut in self.cuts]
        if len(ids) != len(set(ids)):
            raise ValueError("Cada categoria só pode ter um corte.")
        return self


class SimulationMonth(BaseModel):
    month: str
    current_balance: Decimal
    simulated_balance: Decimal


class SimulationResponse(BaseModel):
    months: list[SimulationMonth]
    final_difference: Decimal
    cuts_savings: Decimal
    installment_amount: Decimal | None
    total_interest: Decimal | None
    lowest_balance: Decimal
    lowest_balance_month: str
    first_negative_month: str | None


class CutSuggestion(BaseModel):
    category_id: int
    category_name: str
    category_color: str
    monthly_average: Decimal
    percent: int
    yearly_savings: Decimal
