"""
Endpoints REST do orçamento por categoria.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today
from app.db.session import get_db
from app.models import Budget, Category
from app.schemas.budget import BudgetOverview, BudgetUpdate
from app.services import budget as budget_service

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("", response_model=BudgetOverview, summary="Situação do orçamento em um mês")
def get_budgets(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
    month: Annotated[int, Query(ge=1, le=12)],
    year: Annotated[int, Query(ge=2000, le=2100)],
):
    return budget_service.get_overview(db, month, year, today)


@router.put(
    "/{category_id}", status_code=status.HTTP_204_NO_CONTENT,
    summary="Definir o limite mensal de uma categoria",
)
def set_budget(category_id: int, payload: BudgetUpdate, db: Annotated[Session, Depends(get_db)]) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    db.merge(Budget(category_id=category_id, monthly_limit=payload.monthly_limit))
    db.commit()


@router.delete(
    "/{category_id}", status_code=status.HTTP_204_NO_CONTENT,
    summary="Remover o limite de uma categoria",
)
def delete_budget(category_id: int, db: Annotated[Session, Depends(get_db)]) -> None:
    budget = db.get(Budget, category_id)
    if budget is not None:
        db.delete(budget)
        db.commit()
