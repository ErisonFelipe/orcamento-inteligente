"""
Schemas Pydantic da importação de extratos.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.transaction import TransactionBase, TransactionCreate

ExternalId = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

# already_imported: este lançamento já entrou por um extrato.
# possible_duplicate: há uma transação parecida, lançada à mão.
# card_payment: pagamento de fatura, que não é gasto nem receita nova.
StatementNote = Literal["already_imported", "possible_duplicate", "card_payment"]


class StatementItem(TransactionBase):
    external_id: ExternalId
    note: StatementNote | None
    selected: bool


class StatementPreview(BaseModel):
    is_credit_card: bool
    items: list[StatementItem]


class ImportItem(TransactionCreate):
    external_id: ExternalId


class ImportRequest(BaseModel):
    items: Annotated[list[ImportItem], Field(min_length=1, max_length=5000)]


class ImportResult(BaseModel):
    created: int
    skipped: int
