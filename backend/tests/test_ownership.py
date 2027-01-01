"""Uma conta nunca vê nem altera os dados de outra."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import sessionmaker

from app.api.v1.endpoints.dashboard import get_today
from app.db.ownership import Owned, OwnedKey
from app.db.session import get_db
from app.main import app
from app.models import Transaction
from tests.conftest import TODAY
from tests.test_auth_api import register

OWNED_TABLES = {m.__tablename__ for base in (Owned, OwnedKey) for m in base.__subclasses__()}
MONTH = {"month": 12, "year": 2026}
READS = [
    ("/transactions", {}), ("/transactions", {"category": "Mercado"}), ("/transactions/calendar", MONTH),
    ("/transactions/ids", {}), ("/transactions/accounts", {}),
    ("/categories", {}), ("/investments", {}), ("/balance", {}), ("/budgets", MONTH), ("/organize", {}),
    ("/imports/openings", {}), ("/simulations/suggestions", {}), ("/dashboard/summary", MONTH),
    ("/dashboard/wealth", {"year": 2026}), ("/dashboard/cashflow", MONTH), ("/dashboard/projection", {}),
    ("/dashboard/recurring-expenses", {}), ("/dashboard/insights", MONTH), ("/dashboard/expense-increases", MONTH),
]


@pytest.fixture
def new_user(engine):
    """Cria contas. Cada requisição usa a própria sessão do banco, como em produção."""
    def session():
        with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as db:
            yield db

    app.dependency_overrides[get_db] = session
    app.dependency_overrides[get_today] = lambda: TODAY

    def create(name):
        client = TestClient(app)
        assert register(client, email=f"{name}@exemplo.com", name=name, code="").status_code == 204
        return client

    yield create
    app.dependency_overrides.clear()


def ok(response):
    assert response.status_code < 300, response.text
    return response.json() if response.content else None


def fill(client):
    """Grava pelo menos uma linha em cada tabela."""
    category = ok(client.post("/api/v1/categories", json={"name": "Mercado", "color": "#112233"}))["id"]
    transactions = [
        ok(client.post("/api/v1/transactions", json={
            "description": description, "amount": "100.00", "type": type_, "date": day, "category_id": category_id,
        }))["id"]
        for day in ("2026-10-05", "2026-11-05", "2026-12-05")
        for description, type_, category_id in (
            ("Feira", "expense", category), ("Salário", "income", None), ("Pix Ana Souza", "expense", None),
        )
    ]
    investment = ok(client.post("/api/v1/investments", json={
        "name": "Tesouro", "type": "Renda Fixa", "amount": "500.00", "date": "2026-11-01", "from_account": "200.00",
    }))["id"]
    ok(client.post("/api/v1/balance/items", json={
        "kind": "asset", "name": "Carro", "value": "30000.00", "monthly_flow": "-300.00",
    }))
    ok(client.put(f"/api/v1/budgets/{category}", json={"monthly_limit": "50.00"}))
    ok(client.post("/api/v1/organize/own-names", json={"name": "Ana Souza"}))
    ok(client.post("/api/v1/imports", json={
        "items": [{
            "external_id": "e" * 64, "account_id": "a" * 64, "description": "Padaria", "amount": "10.00",
            "account": "Nubank", "type": "expense", "date": "2026-12-06", "category_id": category,
        }],
        "openings": [{"account_id": "a" * 64, "label": "Conta", "amount": "1000.00", "date": "2026-10-01"}],
    }))
    return {"category": category, "transaction": transactions[0], "investment": investment, "item": 1}


def read_all(client):
    return [ok(client.get(f"/api/v1{path}", params=params)) for path, params in READS]


def test_todas_as_leituras_sao_conferidas():
    """Rota nova de leitura precisa entrar em READS."""
    routes = {
        route.path.removeprefix("/api/v1") for route in app.routes
        if "GET" in route.methods and route.path.startswith("/api/") and "{" not in route.path
    }
    assert routes - {"/auth/session"} == {path for path, _ in READS}


def test_conta_nova_nao_ve_nada_de_outra(new_user):
    empty = read_all(new_user("vazia"))
    ana = new_user("ana")
    fill(ana)
    assert read_all(ana) != empty
    assert read_all(new_user("bia")) == empty


def test_nao_altera_dados_de_outra(new_user):
    ana, bia = new_user("ana"), new_user("bia")
    ids = fill(ana)
    before = read_all(ana)
    category, name = ids["category"], "ana souza"
    for method, path, body in [
        ("GET", f"/transactions/{ids['transaction']}", None),
        ("PATCH", f"/transactions/{ids['transaction']}", {"amount": "1.00"}),
        ("DELETE", f"/transactions/{ids['transaction']}", None),
        ("GET", f"/categories/{category}", None),
        ("PATCH", f"/categories/{category}", {"name": "Outra"}),
        ("DELETE", f"/categories/{category}", None),
        ("PUT", f"/budgets/{category}", {"monthly_limit": "1.00"}),
        ("GET", f"/investments/{ids['investment']}", None),
        ("PATCH", f"/investments/{ids['investment']}", {"name": "x"}),
        ("DELETE", f"/investments/{ids['investment']}", None),
        ("PUT", f"/balance/items/{ids['item']}", {"kind": "asset", "name": "x", "value": "1", "monthly_flow": "0"}),
        ("DELETE", f"/balance/items/{ids['item']}", None),
        ("DELETE", f"/organize/own-names/{name}", None),
        ("DELETE", f"/imports/openings/{'a' * 64}", None),
        ("POST", "/organize/categories", {"transaction_ids": [ids["transaction"]], "category_id": category}),
    ]:
        assert bia.request(method, f"/api/v1{path}", json=body).status_code == 404, (method, path)
    # Estas não dão erro, mas só valem para a própria conta.
    bia.delete(f"/api/v1/budgets/{category}")
    ok(bia.delete("/api/v1/transactions/clear-all"))
    mine = {"ids": [ids["transaction"]]}
    for action, extra in (("delete", {}), ("update", {"account": "x"}), ("pay", {}), ("repeat", {"months": 2})):
        assert ok(bia.post(f"/api/v1/transactions/actions/{action}", json=mine | extra))["count"] == 0
    exported = bia.post("/api/v1/transactions/export", json=mine | {"format": "csv"}).text
    assert len(exported.splitlines()) == 1
    own = ok(bia.post("/api/v1/categories", json={"name": "Minha", "color": "#000000"}))["id"]
    ok(bia.post("/api/v1/organize/categories", json={"transaction_ids": [ids["transaction"]], "category_id": own}))
    assert read_all(ana) == before


def test_nao_desfaz_acao_de_outra(new_user):
    ana, bia = new_user("ana"), new_user("bia")
    ids = fill(ana)
    undo_id = ok(ana.post("/api/v1/transactions/actions/delete", json={"ids": [ids["transaction"]]}))["undo_id"]
    assert bia.post(f"/api/v1/transactions/undo/{undo_id}").status_code == 404
    ok(ana.post(f"/api/v1/transactions/undo/{undo_id}"))


def test_nao_usa_categoria_de_outra(new_user):
    ana, bia = new_user("ana"), new_user("bia")
    category = fill(ana)["category"]
    item = {"description": "x", "amount": "1.00", "type": "expense", "date": "2026-12-01"}
    assert bia.post("/api/v1/transactions", json={**item, "category_id": category}).status_code == 404
    assert bia.post(
        "/api/v1/transactions/bulk", json={"items": [{**item, "category_id": category}]}
    ).status_code == 404
    own = ok(bia.post("/api/v1/transactions", json=item))["id"]
    assert bia.patch(f"/api/v1/transactions/{own}", json={"category_id": category}).status_code == 404


def test_duas_contas_podem_ter_os_mesmos_dados(new_user):
    # Um casal que importa o extrato da mesma conta conjunta, por exemplo.
    ana, bia = new_user("ana"), new_user("bia")
    fill(ana)
    fill(bia)

    def without_ids(value):
        if isinstance(value, dict):
            return {k: without_ids(v) for k, v in value.items() if not re.search(r"id$|ids$|_at$", k)}
        if isinstance(value, list):
            # /transactions/ids é uma lista só de ids: resta comparar a quantidade.
            return len(value) if value and all(type(v) is int for v in value) else [without_ids(v) for v in value]
        return value

    assert without_ids(read_all(ana)) == without_ids(read_all(bia))


def test_todo_sql_filtra_pela_conta(new_user, engine):
    """Pega também o vazamento que, por acaso, não mudaria o resultado."""
    statements = []
    event.listen(engine, "before_cursor_execute", lambda c, cur, sql, *_: statements.append(sql))
    ana = new_user("ana")
    fill(ana)
    read_all(ana)
    checked = 0
    for sql in statements:
        # Pela chave, o SQLAlchemy só relê ou grava um objeto que já passou pelo
        # filtro. A busca por id de outra conta é coberta por test_nao_altera_dados_de_outra.
        if sql.startswith("INSERT") or re.search(r"WHERE (\w+\.)?(id|category_id) = \?$", sql):
            continue
        for table, alias in re.findall(r"(?:FROM|JOIN|UPDATE|,)\s+(\w+)(?: AS (\w+))?", sql):
            if table in OWNED_TABLES:
                checked += 1
                assert f"{alias or table}.user_id =" in sql, sql
    assert checked > 50


def test_sem_usuario_nao_le_nem_grava(engine, new_user):
    fill(new_user("ana"))
    with sessionmaker(bind=engine)() as db:
        assert db.query(Transaction).count() == 0
