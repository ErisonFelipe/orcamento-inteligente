from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today
from app.crud import investment as crud_investment
from app.db.session import get_db
from app.models import Investment
from app.schemas.investment import (
    AporteCreate, EventCreate, EventRead, InvestmentBulkCreate, InvestmentCreate, InvestmentRead, InvestmentUpdate,
)
from app.services import positions

router = APIRouter(prefix="/investments", tags=["investments"])


def _run(db: Session, action: Callable[[], None]) -> None:
    """Executa a movimentação inteira ou nada dela."""
    try:
        action()
    except positions.PositionError as error:
        db.rollback()
        raise HTTPException(409, str(error)) from error


def _get_locked(db: Session, investment_id: int) -> Investment:
    # A trava evita que dois cliques seguidos resgatem o mesmo dinheiro.
    obj = db.scalar(select(Investment).where(Investment.id == investment_id).with_for_update())
    if not obj:
        raise HTTPException(404, "Investimento não encontrado.")
    return obj

@router.post("", response_model=InvestmentRead, status_code=status.HTTP_201_CREATED)
def create(payload: InvestmentCreate, db: Annotated[Session, Depends(get_db)]):
    return crud_investment.create(db, payload)

@router.post("/bulk", response_model=list[InvestmentRead], status_code=status.HTTP_201_CREATED)
def create_bulk(payload: InvestmentBulkCreate, db: Annotated[Session, Depends(get_db)]):
    """
    Cria várias alocações de um único aporte.
    """
    if not payload.items:
        raise HTTPException(status_code=400, detail="A lista de alocações está vazia.")
    return crud_investment.create_bulk(db, payload.items)

@router.get("", response_model=list[InvestmentRead])
def list_all(response: Response, db: Annotated[Session, Depends(get_db)], skip: int = 0, limit: int = 50):
    items, total = crud_investment.get_multi(db, skip=skip, limit=limit)
    response.headers["X-Total-Count"] = str(total)
    return items

@router.get("/{investment_id}", response_model=InvestmentRead)
def get_one(investment_id: int, db: Annotated[Session, Depends(get_db)]):
    obj = crud_investment.get(db, investment_id)
    if not obj: raise HTTPException(404, "Investimento não encontrado.")
    return obj

@router.patch("/{investment_id}", response_model=InvestmentRead)
def update_investment(investment_id: int, payload: InvestmentUpdate, db: Annotated[Session, Depends(get_db)], today: Today):
    obj = crud_investment.get(db, investment_id)
    if not obj: raise HTTPException(404, "Investimento não encontrado.")
    return crud_investment.update(db, obj, payload, today)

@router.delete("/{investment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_investment(investment_id: int, db: Annotated[Session, Depends(get_db)]):
    obj = crud_investment.get(db, investment_id)
    if not obj: raise HTTPException(404, "Investimento não encontrado.")
    _run(db, lambda: positions.delete(db, obj))


@router.post("/aportes", status_code=status.HTTP_204_NO_CONTENT, summary="Comprar ativos com dinheiro novo e com o caixa")
def create_aporte(payload: AporteCreate, db: Annotated[Session, Depends(get_db)]) -> None:
    _run(db, lambda: positions.add_aporte(db, payload))


@router.get("/{investment_id}/events", response_model=list[EventRead], summary="Movimentações, da mais recente à mais antiga")
def list_events(investment_id: int, db: Annotated[Session, Depends(get_db)]):
    obj = crud_investment.get(db, investment_id)
    if not obj:
        raise HTTPException(404, "Investimento não encontrado.")
    return sorted(obj.events, key=lambda event: (event.date, event.id), reverse=True)


@router.post("/{investment_id}/events", status_code=status.HTTP_204_NO_CONTENT, summary="Aportar mais, resgatar ou registrar provento")
def create_event(investment_id: int, payload: EventCreate, db: Annotated[Session, Depends(get_db)]) -> None:
    obj = _get_locked(db, investment_id)
    _run(db, lambda: positions.add_event(db, obj, payload))


@router.delete("/{investment_id}/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Desfazer uma movimentação")
def undo_event(investment_id: int, event_id: int, db: Annotated[Session, Depends(get_db)]) -> None:
    obj = _get_locked(db, investment_id)
    event = next((e for e in obj.events if e.id == event_id), None)
    if event is None:
        raise HTTPException(404, "Movimentação não encontrada.")
    _run(db, lambda: positions.undo_event(db, event))
