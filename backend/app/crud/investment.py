from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.investment import Investment
from app.schemas.investment import InvestmentCreate, InvestmentUpdate
from app.services import positions


def create(db: Session, obj_in: InvestmentCreate) -> Investment:
    db_obj = Investment(**obj_in.model_dump())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def create_bulk(db: Session, obj_in: list[InvestmentCreate]) -> list[Investment]:
    """
    Insere várias alocações de investimento de uma vez.
    """
    db_objs = [Investment(**item.model_dump()) for item in obj_in]
    db.add_all(db_objs)
    db.commit()
    for obj in db_objs:
        db.refresh(obj)
    return db_objs

def get(db: Session, investment_id: int) -> Investment | None:
    return db.get(Investment, investment_id)

def get_multi(db: Session, *, skip: int = 0, limit: int = 50) -> tuple[list[Investment], int]:
    total = db.scalar(select(func.count()).select_from(Investment)) or 0
    stmt = select(Investment).order_by(Investment.date.desc(), Investment.id.desc()).offset(skip).limit(limit)
    items = list(db.scalars(stmt).all())
    return items, total

def update(db: Session, db_obj: Investment, obj_in: InvestmentUpdate, today: date) -> Investment:
    dados = obj_in.model_dump(exclude_unset=True)
    novo_valor = dados.get("current_value")
    if novo_valor is not None and novo_valor != positions.value_of(db_obj):
        positions.log_valuation(db_obj, novo_valor, today)
    for campo, valor in dados.items():
        setattr(db_obj, campo, valor)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj
