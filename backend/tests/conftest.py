"""
Os testes usam um SQLite em memória, criado do zero a cada teste.
Eles nunca se conectam ao PostgreSQL configurado no .env.
"""

import os

# Precisa vir antes de importar `app`. Variáveis de ambiente têm prioridade
# sobre o .env, então nem por acidente os dados reais são alcançados.
os.environ.update(
    DB_USER="teste", DB_PASSWORD="teste", DB_HOST="banco-de-teste.invalid",
    DB_NAME="teste", DEBUG="False", APP_ENV="development", APP_PASSWORD="",
)

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.endpoints.dashboard import get_today
from app.core import security
from app.db.base import Base
from app.db.ownership import set_current_user
from app.db.session import get_db
from app.main import app
from app.models import Category, Transaction, TransactionType, User

TODAY = date(2026, 12, 10)


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def add_to_char(connection, _):
        # O SQLite não tem to_char; o app só usa o formato 'YYYY-MM'.
        connection.execute("PRAGMA foreign_keys = ON")
        connection.create_function("to_char", 2, lambda value, _format: value[:7])

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    """Sessão de banco em nome de uma conta já cadastrada."""
    with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as session:
        user = User(name="Ana", email="ana@exemplo.com", password_hash="não usada")
        session.add(user)
        session.commit()
        set_current_user(session, user.id)
        yield session


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_today] = lambda: TODAY
    # Sem o `with`, o startup (que usa o banco real) não é executado.
    test_client = TestClient(app)
    test_client.cookies.set(security.COOKIE_NAME, security.create_session(db.get(User, db.info["user_id"])))
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def add(db):
    categories: dict[str, Category] = {}

    def _add(description: str, amount: str, type_: str, day: str, category: str | None = None):
        if category and category not in categories:
            categories[category] = Category(name=category, color="#000000")
            db.add(categories[category])
            db.flush()
        db.add(Transaction(
            description=description, amount=Decimal(amount), type=TransactionType(type_),
            date=date.fromisoformat(day),
            category_id=categories[category].id if category else None,
        ))
        db.commit()

    return _add
