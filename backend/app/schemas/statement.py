"""
Schemas Pydantic da importação de extratos.
"""

import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Base64Bytes, BaseModel, ConfigDict, Field

from app.schemas.transaction import TransactionBase, TransactionCreate

Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

# already_imported: este lançamento já entrou por um extrato.
# possible_duplicate: há uma transação parecida, lançada à mão.
# own_transfer: o mesmo valor saiu de uma conta e entrou em outra.
# card_payment: pagamento de fatura, que não é gasto nem receita nova.
# unclear_sign: o PDF não deixa claro se o dinheiro entrou ou saiu.
# investment: aplicação ou resgate, que se registra em Investimentos.
StatementNote = Literal["already_imported", "possible_duplicate", "own_transfer", "card_payment", "investment", "unclear_sign"]


class StatementFile(BaseModel):
    name: Annotated[str, Field(max_length=255)]
    content: Base64Bytes


class PreviewRequest(BaseModel):
    files: Annotated[list[StatementFile], Field(min_length=1, max_length=50)]


class StatementItem(TransactionBase):
    external_id: Sha256
    account_id: Sha256
    note: StatementNote | None
    selected: bool


class OpeningSuggestion(BaseModel):
    amount: Decimal | None  # None quando o banco não informa o saldo
    date: datetime.date
    selected: bool


class StatementAccount(BaseModel):
    id: Sha256
    label: str
    is_credit_card: bool
    # Se a soma dos lançamentos chega ao saldo do banco. None: sem como conferir.
    matches_balance: bool | None
    opening: OpeningSuggestion | None  # None para cartões e contas que já têm um


class StatementPreview(BaseModel):
    accounts: list[StatementAccount]
    items: list[StatementItem]


class PdfLayout(BaseModel):
    layout: str


class ImportItem(TransactionCreate):
    external_id: Sha256
    account_id: Sha256


class Opening(BaseModel):
    account_id: Sha256
    label: Annotated[str, Field(min_length=1, max_length=100)]
    amount: Annotated[Decimal, Field(max_digits=12, decimal_places=2)]
    date: datetime.date

    model_config = ConfigDict(from_attributes=True)


class ImportRequest(BaseModel):
    items: Annotated[list[ImportItem], Field(max_length=5000)]
    openings: Annotated[list[Opening], Field(max_length=50)] = []


class ImportResult(BaseModel):
    created: int
    skipped: int
