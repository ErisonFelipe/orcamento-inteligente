"""
Ponto de entrada da API — Orçamento Inteligente.
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.migrate import prepare_database
from app.db.ownership import UnknownCategoryError
from app.db.session import engine, get_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    # === STARTUP ===
    prepare_database(engine)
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


@app.exception_handler(UnknownCategoryError)
def unknown_category(_request: Request, _error: UnknownCategoryError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Categoria não encontrada."})


@app.get("/", tags=["health"], summary="Health check")
def root(db: Annotated[Session, Depends(get_db)]) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "app": settings.APP_NAME,
        "status": "ok",
        "version": app.version,
        "docs": "/docs",
    }