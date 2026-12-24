"""
Schemas Pydantic da organização das transações.
"""

from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.models.transaction import TransactionType


def _clean_name(value: str) -> str:
    name = " ".join(value.lower().split())
    # Só letras: "%" ou um pedaço de CNPJ casaria com transações demais.
    if len(name) < 5 or not all(c.isalpha() or c == " " for c in name):
        raise ValueError("Use o nome como aparece no extrato, só com letras e pelo menos 5 delas.")
    return name


OwnNameText = Annotated[str, Field(max_length=100), AfterValidator(_clean_name)]


class OwnNameCreate(BaseModel):
    name: OwnNameText


class OwnNameItem(BaseModel):
    name: str
    transactions: int


class UncategorizedGroup(BaseModel):
    title: str
    detail: str | None
    type: TransactionType
    count: int
    total: Decimal
    transaction_ids: list[int]


class OrganizeOverview(BaseModel):
    own_names: list[OwnNameItem]
    groups: list[UncategorizedGroup]


class CategorizeRequest(BaseModel):
    transaction_ids: Annotated[list[int], Field(min_length=1, max_length=10000)]
    category_id: int


class CashUpdate(BaseModel):
    amount: Annotated[Decimal, Field(max_digits=12, decimal_places=2)]
