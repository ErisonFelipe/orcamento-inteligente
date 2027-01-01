"""
Endpoints REST da entidade Transaction.
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today
from app.crud import transaction as crud_transaction
from app.db.session import get_db
from app.schemas.transaction import (
    BulkRepeat,
    BulkResult,
    BulkUpdate,
    ExportRequest,
    TransactionFilters,
    TransactionIds,
    TransactionListItem,
    TransactionListQuery,
    TransactionCreate,
    TransactionRead,
    TransactionUpdate,
    TransactionPredictPayload,
    TransactionPredictResult,
    TransactionBulkCreate,
    TransactionListResult,
)
from app.services import bulk, export
from app.services.categorizer import category_predictor
from app.services.installments import summarize_installments

router = APIRouter(prefix="/transactions", tags=["transactions"])


# ---------------------------------------------------------------------------
# POST /transactions — criar
# ---------------------------------------------------------------------------
@router.post(
    "",
    response_model=TransactionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar uma transação",
)
def create_transaction(
    payload: TransactionCreate,
    db: Annotated[Session, Depends(get_db)],
) -> TransactionRead:
    return crud_transaction.create(db, payload)

@router.post(
    "/bulk",
    response_model=list[TransactionRead],
    status_code=status.HTTP_201_CREATED,
    summary="Criar transações em lote",
)
def create_transactions_bulk(
    payload: TransactionBulkCreate,
    db: Annotated[Session, Depends(get_db)],
):
    if not payload.items:
        raise HTTPException(status_code=400, detail="A lista de transações está vazia.")
    return crud_transaction.create_bulk(db, payload.items)


# ---------------------------------------------------------------------------
# POST /transactions/predict-category — predição de IA
# ---------------------------------------------------------------------------
@router.post(
    "/predict-category",
    response_model=TransactionPredictResult,
    summary="Sugerir categoria via IA",
)
def predict_category(
    payload: TransactionPredictPayload,
    db: Annotated[Session, Depends(get_db)],
) -> TransactionPredictResult:
    category_id = category_predictor(db)(payload.description)
    return TransactionPredictResult(category_id=category_id)


# ---------------------------------------------------------------------------
# GET /transactions — listar
# ---------------------------------------------------------------------------
@router.get("", response_model=TransactionListResult, summary="Listar transações (paginado, com filtros)")
def list_transactions(
    db: Annotated[Session, Depends(get_db)],
    response: Response,
    query: Annotated[TransactionListQuery, Query()],
    today: Today,
) -> TransactionListResult:
    rows = crud_transaction.get_multi(db, query, today, skip=query.skip, limit=query.limit, sort=query.sort)
    total, income, expense, day_totals = crud_transaction.get_totals(db, query, today, {t.date for t in rows})
    series = crud_transaction.get_installments(db, rows)
    items = []
    for row in rows:
        item = TransactionListItem.model_validate(row)
        item.installment = summarize_installments(row, series[row.id], today)
        items.append(item)
    response.headers["X-Total-Count"] = str(total)
    return TransactionListResult(
        items=items, total=total, total_income=income, total_expense=expense, day_totals=day_totals,
    )


@router.get("/ids", response_model=list[int], summary="Ids de todas as transações que passam nos filtros")
def list_transaction_ids(
    db: Annotated[Session, Depends(get_db)], filters: Annotated[TransactionFilters, Query()], today: Today,
):
    return crud_transaction.get_ids(db, filters, today)


@router.get("/accounts", response_model=list[str], summary="Contas já usadas nas transações")
def list_accounts(db: Annotated[Session, Depends(get_db)]):
    return crud_transaction.get_accounts(db)


# ---------------------------------------------------------------------------
# Ações em massa. Todas podem ser desfeitas.
# ---------------------------------------------------------------------------
@router.post("/actions/delete", response_model=BulkResult, summary="Excluir várias transações")
def bulk_delete(payload: TransactionIds, db: Annotated[Session, Depends(get_db)]):
    return bulk.delete(db, payload.ids)


@router.post("/actions/update", response_model=BulkResult, summary="Mudar a categoria ou a conta de várias")
def bulk_update(payload: BulkUpdate, db: Annotated[Session, Depends(get_db)]):
    return bulk.update(db, payload.ids, payload.model_dump(exclude_unset=True, exclude={"ids"}))


@router.post("/actions/pay", response_model=BulkResult, summary="Marcar como pagas hoje as que são futuras")
def bulk_pay(payload: TransactionIds, db: Annotated[Session, Depends(get_db)], today: Today):
    return bulk.pay(db, payload.ids, today)


@router.post("/actions/repeat", response_model=BulkResult, summary="Repetir nos próximos meses")
def bulk_repeat(payload: BulkRepeat, db: Annotated[Session, Depends(get_db)], today: Today):
    return bulk.repeat(db, payload.ids, payload.months, today)


@router.post("/undo/{undo_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Desfazer uma ação em massa")
def undo(undo_id: int, db: Annotated[Session, Depends(get_db)]) -> None:
    if not bulk.undo(db, undo_id):
        raise HTTPException(status_code=404, detail="Esta ação não pode mais ser desfeita.")


@router.post("/export", summary="Baixar transações em CSV ou OFX")
def export_transactions(payload: ExportRequest, db: Annotated[Session, Depends(get_db)], today: Today) -> Response:
    rows = bulk.load(db, payload.ids)
    if payload.format == "csv":
        content, media_type = export.to_csv(rows, today), "text/csv; charset=utf-8"
    else:
        content, media_type = export.to_ofx(rows, today), "application/x-ofx"
    return Response(content.encode(), media_type=media_type)


@router.delete("/clear-all", response_model=BulkResult, summary="Apagar TODAS as transações, de todos os meses")
def clear_all_transactions(db: Annotated[Session, Depends(get_db)], today: Today):
    return bulk.clear_all(db, today)


# ---------------------------------------------------------------------------
# GET /transactions/calendar — buscar todas as transações de um mês
# ---------------------------------------------------------------------------
@router.get(
    "/calendar",
    response_model=list[TransactionRead],
    summary="Listar transações para o calendário",
)
def list_calendar_transactions(
    db: Annotated[Session, Depends(get_db)],
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
) -> list[TransactionRead]:
    """
    Retorna todas as transações de um mês específico, sem paginação.
    Usado para renderizar o calendário financeiro.
    """
    # Define o primeiro e o último dia do mês
    import calendar
    from datetime import date
    
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    
    filters = TransactionFilters(date_from=first_day, date_to=last_day)
    return crud_transaction.get_multi(db, filters, last_day, limit=500)  # Limite de segurança


# ---------------------------------------------------------------------------
# GET /transactions/{id} — buscar por ID
# ---------------------------------------------------------------------------
@router.get(
    "/{transaction_id}",
    response_model=TransactionRead,
    summary="Buscar transação por ID",
)
def get_transaction(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> TransactionRead:
    tx = crud_transaction.get(db, transaction_id)
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transação com id={transaction_id} não encontrada.",
        )
    return tx


# ---------------------------------------------------------------------------
# GET /transactions/{id}/series — parcelas ou repetições do mesmo lançamento
# ---------------------------------------------------------------------------
@router.get(
    "/{transaction_id}/series",
    response_model=list[TransactionRead],
    summary="Listar as parcelas ou repetições criadas junto com a transação",
)
def get_transaction_series(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
):
    return crud_transaction.get_series(db, get_transaction(transaction_id, db))


# ---------------------------------------------------------------------------
# PATCH /transactions/{id} — atualizar parcialmente
# ---------------------------------------------------------------------------
@router.patch(
    "/{transaction_id}",
    response_model=TransactionRead,
    summary="Atualizar transação (parcial)",
)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> TransactionRead:
    tx = crud_transaction.get(db, transaction_id)
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transação com id={transaction_id} não encontrada.",
        )
    return crud_transaction.update(db, tx, payload)


# ---------------------------------------------------------------------------
# DELETE /transactions/{id} — remover
# ---------------------------------------------------------------------------
@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remover transação, ou a série inteira dela",
)
def delete_transaction(
    transaction_id: int,
    db: Annotated[Session, Depends(get_db)],
    series: Annotated[bool, Query(description="Remover também as outras parcelas ou repetições")] = False,
) -> None:
    tx = crud_transaction.get(db, transaction_id)
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transação com id={transaction_id} não encontrada.",
        )
    crud_transaction.delete(db, crud_transaction.get_series(db, tx) if series else [tx])