"""
Ponto de entrada da API — Orçamento Inteligente.
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine, get_db, SessionLocal
from app.services.categorizer import categorizer
import app.models

@asynccontextmanager
async def lifespan(app: FastAPI):
    # === STARTUP ===
    with engine.begin() as connection:
        # A API roda em mais de um processo, e todos passam por aqui. A trava
        # evita que dois tentem criar a mesma tabela ao mesmo tempo.
        connection.execute(text("SELECT pg_advisory_xact_lock(20261224)"))
        Base.metadata.create_all(bind=connection)
    print(f"[startup] Tabelas garantidas: {list(Base.metadata.tables.keys())}")
    
    print("[startup] Verificando modelo de IA...")
    db = SessionLocal()
    try:
        from app.models import Transaction
        count = db.query(Transaction).count()
        if count > 0:
            treinado = categorizer.train(db)
            print(f"[startup] Modelo de IA treinado: {treinado}")
        else:
            print("[startup] Banco vazio, IA aguardando dados.")
    except Exception as e:
        print(f"[startup] Aviso: IA não treinada ainda ({e})")
    finally:
        db.close()

    print(f"[startup] {settings.APP_NAME} pronto em /api/v1")
    yield
    print("[shutdown] Encerrando aplicação...")

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description=(
        "API do Orçamento Inteligente — controle de receitas, despesas "
        "e orçamentos com insights automáticos."
    ),
    lifespan=lifespan,
    docs_url="/docs" if settings.APP_ENV == "development" else None,
    redoc_url="/redoc" if settings.APP_ENV == "development" else None,
    openapi_url="/openapi.json" if settings.APP_ENV == "development" else None,
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/", tags=["health"], summary="Health check")
def root(db: Annotated[Session, Depends(get_db)]) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "app": settings.APP_NAME,
        "status": "ok",
        "version": app.version,
        "docs": "/docs",
    }