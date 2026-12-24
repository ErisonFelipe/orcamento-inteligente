from fastapi import APIRouter, Depends

from app.api.v1.endpoints import (
    auth, balance, budgets, categories, dashboard, imports, investments, organize, simulations, transactions,
)
from app.core.security import require_session

# Rotas novas entram aqui, para já nascerem protegidas pelo login.
protected_router = APIRouter(dependencies=[Depends(require_session)])
protected_router.include_router(transactions.router)
protected_router.include_router(categories.router)
protected_router.include_router(dashboard.router)
protected_router.include_router(investments.router)
protected_router.include_router(budgets.router)
protected_router.include_router(simulations.router)
protected_router.include_router(imports.router)
protected_router.include_router(balance.router)
protected_router.include_router(organize.router)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(protected_router)
