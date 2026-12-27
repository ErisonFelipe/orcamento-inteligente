"""
Endpoints REST para organizar as transações importadas.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today, load_entries
from app.db.session import get_db
from app.models import Category, OwnName
from app.schemas.organize import CashUpdate, CategorizeRequest, OrganizeOverview, OwnNameCreate
from app.services import organize
from app.services.balance import balance_offset
from app.services.projection import project

router = APIRouter(prefix="/organize", tags=["organize"])


def _find_name(db: Session, name: str) -> OwnName | None:
    return db.scalar(select(OwnName).where(OwnName.name == name))


@router.get("", response_model=OrganizeOverview, summary="O que falta organizar")
def get_overview(db: Annotated[Session, Depends(get_db)]):
    return organize.get_overview(db)


@router.post("/categories", status_code=status.HTTP_204_NO_CONTENT, summary="Categorizar várias transações")
def categorize(payload: CategorizeRequest, db: Annotated[Session, Depends(get_db)]) -> None:
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    organize.categorize(db, payload.transaction_ids, payload.category_id)


@router.post("/own-names", status_code=status.HTTP_204_NO_CONTENT, summary="Cadastrar um nome do dono das contas")
def add_own_name(payload: OwnNameCreate, db: Annotated[Session, Depends(get_db)]) -> None:
    if _find_name(db, payload.name) is None:
        db.add(OwnName(name=payload.name))
        db.commit()


@router.delete("/own-names/{name}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir um nome")
def delete_own_name(name: str, db: Annotated[Session, Depends(get_db)]) -> None:
    item = _find_name(db, name)
    if item is None:
        raise HTTPException(status_code=404, detail="Nome não encontrado.")
    db.delete(item)
    db.commit()


@router.put("/cash", status_code=status.HTTP_204_NO_CONTENT, summary="Corrigir o saldo em conta de hoje")
def set_cash(payload: CashUpdate, db: Annotated[Session, Depends(get_db)], today: Today) -> None:
    current = project(load_entries(db), today, months=0, balance_offset=balance_offset(db)).current_balance
    organize.set_cash(db, payload.amount, current, today)
