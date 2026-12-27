"""
Endpoints REST do balanço patrimonial.
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today, load_entries
from app.db.session import get_db
from app.models import BalanceItem
from app.schemas.balance import BalanceItemWrite, BalanceSheet
from app.services import balance as balance_service, debt

router = APIRouter(prefix="/balance", tags=["balance"])


def _get_item(db: Session, item_id: int) -> BalanceItem:
    item = db.get(BalanceItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item do balanço não encontrado.")
    return item


def _save(db: Session, item: BalanceItem, payload: BalanceItemWrite, today: date) -> None:
    try:
        debt.save(db, item, payload, today)
    except debt.InvalidScheduleError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("", response_model=BalanceSheet, summary="Balanço patrimonial de hoje")
def get_balance(db: Annotated[Session, Depends(get_db)], today: Today):
    return balance_service.get_balance(db, load_entries(db), today)


@router.post("/items", status_code=status.HTTP_204_NO_CONTENT, summary="Cadastrar um bem ou uma dívida")
def create_item(payload: BalanceItemWrite, db: Annotated[Session, Depends(get_db)], today: Today) -> None:
    _save(db, BalanceItem(), payload, today)


@router.put("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Alterar um bem ou uma dívida")
def update_item(
    item_id: int, payload: BalanceItemWrite, db: Annotated[Session, Depends(get_db)], today: Today
) -> None:
    _save(db, _get_item(db, item_id), payload, today)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir um bem ou uma dívida")
def delete_item(item_id: int, db: Annotated[Session, Depends(get_db)], today: Today) -> None:
    debt.remove(db, _get_item(db, item_id), today)
