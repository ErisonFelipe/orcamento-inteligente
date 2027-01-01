"""
Schemas Pydantic para a entidade Transaction.
"""

from datetime import date as DateType, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.transaction import TransactionType
# Importamos o schema de Categoria para aninhar na resposta
from app.schemas.category import CategoryRead


# Nome em branco vira "sem conta".
Account = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]


class TransactionBase(BaseModel):
    """Campos comuns aos schemas de Transaction."""
    description: Annotated[str, Field(min_length=1, max_length=255)]
    amount: Annotated[
        Decimal,
        Field(gt=0, max_digits=12, decimal_places=2),
    ]
    type: TransactionType
    # Mudança principal: agora é um ID de categoria opcional
    category_id: int | None = None 
    account: Account | None = None
    date: DateType


class TransactionCreate(TransactionBase):
    """Payload do POST /transactions."""
    pass


class TransactionUpdate(BaseModel):
    """Payload do PATCH /transactions/{id} (todos opcionais)."""
    description: Annotated[str | None, Field(min_length=1, max_length=255)] = None
    amount: Annotated[
        Decimal | None,
        Field(gt=0, max_digits=12, decimal_places=2),
    ] = None
    type: TransactionType | None = None
    category_id: int | None = None
    account: Account | None = None
    date: DateType | None = None


class TransactionRead(TransactionBase):
    """Resposta das rotas GET /transactions."""
    id: int
    title: str
    detail: str | None
    own_transfer: bool
    created_at: datetime
    updated_at: datetime
    
    # Aqui está a mágica: o Pydantic vai ler o relacionamento do SQLAlchemy
    # e devolver o objeto completo { id, name, color... } no JSON.
    category: CategoryRead | None = None

    model_config = ConfigDict(from_attributes=True)
    

class TransactionPredictPayload(BaseModel):
    """Payload para pedir uma sugestão de categoria."""
    description: str = Field(min_length=1, max_length=255)


class TransactionPredictResult(BaseModel):
    """Resposta da IA com o ID da categoria sugerida."""
    category_id: int | None
    
class TransactionBulkCreate(BaseModel):
    """Payload para criar várias transações de uma vez."""
    items: list[TransactionCreate]


class Installment(BaseModel):
    """A parcela (ou repetição) dentro da compra, dívida ou renda a que pertence."""
    number: int
    count: int
    # Quantas estão lançadas no app. Se forem menos que `count`, as somas são parciais.
    launched: int
    paid_count: int
    total: Decimal
    paid: Decimal
    remaining: Decimal
    next_due: DateType | None
    last_due: DateType


class TransactionListItem(TransactionRead):
    installment: Installment | None = None


class TransactionListResult(BaseModel):
    items: list[TransactionListItem]
    total: int
    total_income: Decimal
    total_expense: Decimal
    # Receitas menos despesas de cada dia que aparece em `items`, contando
    # também o que ficou em outra página.
    day_totals: dict[DateType, Decimal]


PaymentMethod = Literal["pix", "transfer", "debit", "credit", "boleto"]
SortOrder = Literal["date_desc", "date_asc", "amount_desc", "amount_asc", "category", "description"]


class TransactionFilters(BaseModel):
    """Filtros da lista. Os que aceitam vários valores trazem qualquer um deles."""
    type: TransactionType | None = None
    q: Annotated[str | None, Field(max_length=100, description="Parte da descrição")] = None
    category: Annotated[list[str], Field(max_length=50, description="Nomes de categorias")] = []
    category_not: Annotated[list[str], Field(max_length=50, description="Categorias a esconder")] = []
    account: Annotated[list[str], Field(max_length=50, description="Contas; vazio traz as sem conta")] = []
    payment: Annotated[list[PaymentMethod], Field(max_length=5)] = []
    status: Annotated[Literal["paid", "planned"] | None, Field(description="Data até hoje ou futura")] = None
    amount_min: Annotated[Decimal | None, Field(ge=0)] = None
    amount_max: Annotated[Decimal | None, Field(ge=0)] = None
    date_from: DateType | None = None
    date_to: DateType | None = None
    series: Annotated[int | None, Field(description="Parcelas da mesma compra desta transação")] = None


class TransactionListQuery(TransactionFilters):
    skip: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int, Field(ge=1, le=200)] = 50
    sort: SortOrder = "date_desc"


class TransactionIds(BaseModel):
    ids: Annotated[list[int], Field(min_length=1, max_length=20000)]


class BulkUpdate(TransactionIds):
    """Só os campos enviados mudam; `null` limpa o campo."""
    category_id: int | None = None
    account: Account | None = None


class BulkRepeat(TransactionIds):
    months: Annotated[int, Field(ge=1, le=48)]


class ExportRequest(TransactionIds):
    format: Literal["csv", "ofx"]


class BulkResult(BaseModel):
    """`undo_id` é None quando nada mudou."""
    count: int
    undo_id: int | None
