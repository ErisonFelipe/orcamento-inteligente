from fastapi import APIRouter

from app.api.v1.endpoints import transactions, categories, dashboard, investments, budgets, simulations, imports

api_router = APIRouter()

api_router.include_router(transactions.router)
api_router.include_router(categories.router)
api_router.include_router(dashboard.router) # Nova rota
api_router.include_router(investments.router)
api_router.include_router(budgets.router)
api_router.include_router(simulations.router)
api_router.include_router(imports.router)
