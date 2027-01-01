"""
Schemas Pydantic para a entidade Investment.
"""

from __future__ import annotations

import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class InvestmentDetails(BaseModel):
    """Dados que só fazem sentido para algumas classes de investimento."""
    rate: Annotated[str | None, Field(max_length=60)] = None
    liquidity: Literal["daily", "maturity"] | None = None
    maturity: datetime.date | None = None
    quantity: Annotated[Decimal | None, Field(gt=0, max_digits=18, decimal_places=8)] = None


class InvestmentBase(InvestmentDetails):
    name: Annotated[str, Field(min_length=1, max_length=255)]
    type: Annotated[str, Field(min_length=1, max_length=50)]
    amount: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
    current_value: Annotated[Decimal | None, Field(max_digits=12, decimal_places=2)] = None 
    date: datetime.date  # Usando datetime.date para evitar conflito
    # Quanto saiu da conta corrente. Nulo significa o valor aportado inteiro;
    # zero, um investimento que já existia antes do app.
    from_account: Annotated[Decimal | None, Field(ge=0, max_digits=12, decimal_places=2)] = None
    # Quanto ainda vai sair da conta. Não mexe no saldo até a baixa.
    pending_debit: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)] = Decimal(0)


class InvestmentCreate(InvestmentBase):
    pass


class InvestmentUpdate(InvestmentDetails):
    name: Annotated[str | None, Field(min_length=1, max_length=255)] = None
    type: Annotated[str | None, Field(min_length=1, max_length=50)] = None
    amount: Annotated[Decimal | None, Field(gt=0, max_digits=12, decimal_places=2)] = None
    current_value: Annotated[Decimal | None, Field(max_digits=12, decimal_places=2)] = None
    date: datetime.date | None = None  # Usando datetime.date aqui também
    from_account: Annotated[Decimal | None, Field(ge=0, max_digits=12, decimal_places=2)] = None
    pending_debit: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)] = Decimal(0)


class InvestmentRead(InvestmentBase):
    id: int
    # Zero quando tudo já foi resgatado.
    amount: Decimal
    quantity: Decimal | None
    opening_amount: Decimal
    # Lucro das vendas e proventos que saíram do investimento.
    realized_profit: Decimal
    sold_cost: Decimal
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
    
class InvestmentBulkCreate(BaseModel):
    """Payload para criar várias alocações de investimento de uma vez."""
    items: list[InvestmentCreate]


class AporteItem(InvestmentDetails):
    name: Annotated[str, Field(min_length=1, max_length=255)]
    type: Annotated[str, Field(min_length=1, max_length=50)]
    amount: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class AporteCreate(BaseModel):
    """Dinheiro novo (zero para usar só o caixa) e os ativos comprados com ele."""
    date: datetime.date
    amount: Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
    origin: Literal["debited", "pending", "owned"]
    items: Annotated[list[AporteItem], Field(min_length=1)]


ROUTES = {
    "contribution": {"account", "pending", "cash", "none"},
    "withdrawal": {"account", "cash", "none"},
    "income": {"account", "cash", "position", "none"},
}


class EventCreate(BaseModel):
    kind: Literal["contribution", "withdrawal", "income"]
    # De onde o dinheiro veio ou para onde foi.
    route: Literal["account", "pending", "cash", "position", "none"]
    date: datetime.date
    amount: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
    quantity: Annotated[Decimal | None, Field(gt=0, max_digits=18, decimal_places=8)] = None
    # Resgate total, mesmo que o valor recebido seja diferente do atual.
    everything: bool = False

    @model_validator(mode="after")
    def check_route(self):
        if self.route not in ROUTES[self.kind]:
            raise ValueError("destino ou origem inválida para esta movimentação")
        return self


class EventRead(BaseModel):
    id: int
    kind: str
    route: str
    date: datetime.date
    amount: Decimal
    cost_change: Decimal
    quantity_change: Decimal

    model_config = ConfigDict(from_attributes=True)
