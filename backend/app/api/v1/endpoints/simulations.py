"""
Endpoints REST do simulador. Nada aqui altera o banco.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.endpoints.dashboard import Today, load_entries
from app.db.session import get_db
from app.models import Category
from app.schemas.simulation import CutSuggestion, SimulationRequest, SimulationResponse
from app.services import simulation

router = APIRouter(prefix="/simulations", tags=["simulations"])


@router.post("", response_model=SimulationResponse, summary="Simular um cenário")
def run_simulation(payload: SimulationRequest, db: Annotated[Session, Depends(get_db)], today: Today):
    for cut in payload.cuts:
        if db.get(Category, cut.category_id) is None:
            raise HTTPException(status_code=404, detail="Categoria não encontrada.")
    return simulation.simulate(db, load_entries(db), payload, today)


@router.get("/suggestions", response_model=list[CutSuggestion], summary="Sugerir onde cortar")
def get_suggestions(db: Annotated[Session, Depends(get_db)], today: Today):
    return simulation.suggest_cuts(db, today)
