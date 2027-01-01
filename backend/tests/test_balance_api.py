"""Hoje, nos testes, é 10/12/2026 (veja conftest.py)."""

from datetime import date
from decimal import Decimal

import pytest

from app.api.v1.endpoints.dashboard import get_today
from app.models import Category
from app.services.balance import judge

URL = "/api/v1/balance"


def get(client):
    response = client.get(URL)
    assert response.status_code == 200, response.text
    return response.json()


def create(client, kind, name, value, flow="0"):
    response = client.post(f"{URL}/items", json={"kind": kind, "name": name, "value": value, "monthly_flow": flow})
    assert response.status_code == 204, response.text


def lines(result, side):
    return {line["name"]: Decimal(line["value"]) for line in result[side]}


def test_balanco_vazio(client):
    result = get(client)
    assert result["assets"] == result["liabilities"] == []
    assert Decimal(result["net_worth"]) == 0
    assert result["verdict"] == {"level": "unknown", "months_covered": None, "target": None}


def test_balanco_completo(client, add):
    for month in (9, 10, 11):
        add("Salário", "5000", "income", f"2026-{month:02d}-05")
        add("Gastos", "3000", "expense", f"2026-{month:02d}-06")
    for i, day in enumerate(("2026-12-05", "2027-01-05", "2027-02-05"), 1):
        add(f"Notebook ({i}/3)", "500", "expense", day)
    client.post("/api/v1/investments", json={
        "name": "Tesouro", "type": "Renda Fixa", "amount": "4000", "current_value": "5000", "date": "2026-10-01",
    })
    create(client, "asset", "Apartamento alugado", "200000", "1200")
    create(client, "asset", "Carro", "40000", "-900")
    create(client, "liability", "Financiamento", "150000", "-1800")

    result = get(client)
    assert lines(result, "assets") == {
        "Saldo em conta": 1500, "Investimentos": 5000, "Apartamento alugado": 200000, "Carro": 40000,
    }
    # As duas parcelas futuras do notebook são dívida; a já paga, não.
    assert lines(result, "liabilities") == {"Parcelas a vencer": 1000, "Financiamento": 150000}
    assert Decimal(result["total_assets"]) - Decimal(result["total_liabilities"]) == Decimal(result["net_worth"]) == 95500
    assert Decimal(result["monthly_result"]) == 2000
    assert Decimal(result["positive_flow"]) == 1200
    assert Decimal(result["negative_flow"]) == 2700
    assert result["verdict"]["level"] == "building"
    assert Decimal(result["verdict"]["target"]) == 900000


def test_conta_no_vermelho_vira_passivo(client, add):
    add("Compra", "300", "expense", "2026-12-01")
    result = get(client)
    assert result["assets"] == []
    assert lines(result, "liabilities") == {"Saldo negativo em conta": 300}
    assert result["verdict"]["level"] == "negative"


@pytest.mark.parametrize("net_worth, level", [
    (-1, "negative"), (0, "starting"), (5999, "starting"), (6000, "building"),
    (59999, "building"), (60000, "comfortable"), (299999, "comfortable"), (300000, "rich"),
])
def test_niveis_do_veredito(net_worth, level):
    assert judge(Decimal(net_worth), Decimal(1000)).level == level


def test_altera_e_exclui_item(client):
    create(client, "asset", "Moto", "10000")
    item_id = get(client)["assets"][0]["id"]
    client.put(f"{URL}/items/{item_id}", json={"kind": "liability", "name": "Dívida da moto", "value": "4000"})
    result = get(client)
    assert result["assets"] == [] and lines(result, "liabilities") == {"Dívida da moto": 4000}
    assert client.delete(f"{URL}/items/{item_id}").status_code == 204
    assert client.delete(f"{URL}/items/{item_id}").status_code == 404


@pytest.mark.parametrize("change", [{"value": "-1"}, {"kind": "outro"}, {"name": ""}])
def test_recusa_item_invalido(client, change):
    payload = {"kind": "asset", "name": "Casa", "value": "1", **change}
    assert client.post(f"{URL}/items", json=payload).status_code == 422


def create_debt(client, value="250", flow="-100", next_due="2026-12-31", name="Empréstimo"):
    return client.post(f"{URL}/items", json={
        "kind": "liability", "name": name, "value": value, "monthly_flow": flow, "next_due": next_due,
    })


def transactions(client):
    items = client.get("/api/v1/transactions?limit=200").json()["items"]
    return sorted((t["date"], t["description"], Decimal(t["amount"])) for t in items)


def debt_line(client):
    return next(line for line in get(client)["liabilities"] if line["id"] is not None)


@pytest.fixture
def at(client):
    """Muda o dia de hoje."""
    def _at(day):
        client.app.dependency_overrides[get_today] = lambda: date.fromisoformat(day)
    return _at


def test_divida_lanca_as_parcelas_nas_transacoes(client):
    assert create_debt(client).status_code == 204
    assert transactions(client) == [
        ("2026-12-31", "Empréstimo (1/3)", 100),
        ("2027-01-31", "Empréstimo (2/3)", 100),
        ("2027-02-28", "Empréstimo (3/3)", 50),
    ]
    result = get(client)
    # A dívida aparece uma vez só, sem repetir em "Parcelas a vencer".
    assert lines(result, "liabilities") == {"Empréstimo": 250}
    assert result["liabilities"][0]["next_due"] == "2026-12-31"
    assert result["liabilities"][0]["installments_left"] == 3


def test_parcela_paga_reduz_saldo_e_divida(client, add, at):
    add("Salário", "1000", "income", "2026-12-05")
    create_debt(client)
    before = get(client)
    at("2027-01-05")
    result = get(client)
    assert lines(result, "assets") == {"Saldo em conta": 900}
    assert lines(result, "liabilities") == {"Empréstimo": 150}
    assert result["net_worth"] == before["net_worth"]

    at("2027-03-01")
    result = get(client)
    assert lines(result, "liabilities") == {"Empréstimo": 0}
    assert Decimal(result["negative_flow"]) == 0


def test_editar_divida_relanca_so_o_que_falta(client, at):
    create_debt(client)
    at("2027-02-01")  # duas pagas, falta a de 28/02, que vence dia 31
    item_id = debt_line(client)["id"]
    response = client.put(f"{URL}/items/{item_id}", json={
        "kind": "liability", "name": "Banco", "value": "150", "monthly_flow": "-75", "next_due": "2027-03-10",
    })
    assert response.status_code == 204
    assert transactions(client) == [
        ("2026-12-31", "Empréstimo (1/3)", 100),
        ("2027-01-31", "Empréstimo (2/3)", 100),
        ("2027-03-10", "Banco (3/4)", 75),
        ("2027-04-10", "Banco (4/4)", 75),
    ]
    assert Decimal(debt_line(client)["value"]) == 150


def test_editar_so_o_nome_mantem_dia_e_categoria(client, db, at):
    create_debt(client, value="300")
    category = Category(name="Dívidas", color="#000000")
    db.add(category)
    db.commit()
    ids = [t["id"] for t in client.get("/api/v1/transactions").json()["items"]]
    client.post("/api/v1/organize/categories", json={"transaction_ids": ids, "category_id": category.id})
    at("2027-02-01")
    line = debt_line(client)
    client.put(f"{URL}/items/{line['id']}", json={
        "kind": "liability", "name": "Banco", "value": line["value"],
        "monthly_flow": line["monthly_flow"], "next_due": line["next_due"],
    })
    assert transactions(client)[-1] == ("2027-02-28", "Banco (3/3)", 100)
    assert {t["category_id"] for t in client.get("/api/v1/transactions").json()["items"]} == {category.id}


def test_excluir_divida_mantem_o_que_foi_pago(client, at):
    create_debt(client)
    at("2027-01-05")
    client.delete(f"{URL}/items/{debt_line(client)['id']}")
    assert transactions(client) == [("2026-12-31", "Empréstimo (1/3)", 100)]
    assert get(client)["liabilities"][0]["name"] == "Saldo negativo em conta"


def test_apagar_transacoes_nao_aumenta_a_divida(client, at):
    create_debt(client)
    at("2027-01-05")
    assert client.delete("/api/v1/transactions/clear-all").json()["count"] == 3
    result = get(client)
    assert lines(result, "liabilities") == {"Empréstimo": 150}
    assert result["liabilities"][0]["next_due"] is None


def test_divida_sem_data_nao_lanca_nada(client):
    create(client, "liability", "Empréstimo", "250", "-100")
    assert transactions(client) == []


@pytest.mark.parametrize("change", [{"next_due": "2026-12-10"}, {"value": "100000", "flow": "-1"}])
def test_recusa_parcelas_invalidas(client, change):
    response = create_debt(client, **change)
    assert response.status_code == 422 and isinstance(response.json()["detail"], str)
    assert get(client)["liabilities"] == []


def add_history(add, income, expense):
    for month in (9, 10, 11):
        add("Salário", income, "income", f"2026-{month:02d}-05")
        add("Gastos", expense, "expense", f"2026-{month:02d}-06")
    # Dezembro já teve os dois, então a sobra volta a contar em janeiro.
    add("Salário", income, "income", "2026-12-05")
    add("Gastos", expense, "expense", "2026-12-06")


def test_meses_ate_o_patrimonio_zero(client, add):
    add_history(add, "3000", "2000")  # 4000 em conta, sobram 1000 por mês
    create(client, "liability", "Empréstimo", "6500")
    result = get(client)
    assert Decimal(result["net_worth"]) == -2500
    assert result["breakeven"] == {"has_history": True, "months": 3}


def test_pagar_parcela_nao_atrasa_a_virada(client, add):
    add_history(add, "3000", "2000")
    # A parcela sai do saldo e da dívida: o patrimônio melhora os mesmos 1000.
    create_debt(client, value="6500", flow="-500", next_due="2027-01-10")
    assert get(client)["breakeven"] == {"has_history": True, "months": 3}


def test_sem_sobra_o_patrimonio_nao_vira(client, add):
    add_history(add, "2000", "2000")
    create(client, "liability", "Empréstimo", "500")
    assert get(client)["breakeven"] == {"has_history": True, "months": None}


def test_sem_historico_nao_estima_a_virada(client, add):
    add("Salário", "3000", "income", "2026-12-05")
    create(client, "liability", "Empréstimo", "5000")
    assert get(client)["breakeven"] == {"has_history": False, "months": None}


def test_patrimonio_positivo_nao_tem_virada(client):
    create(client, "asset", "Carro", "1000")
    assert get(client)["breakeven"] is None


def test_receita_futura_do_mes_nao_esta_no_saldo(client, add):
    add("Salário", "4962", "income", "2026-12-20")
    add("Salário", "4962", "income", "2027-01-20")
    result = get(client)
    assert Decimal(result["cash"]) == 0
    assert Decimal(result["month_income_left"]) == 4962


@pytest.mark.parametrize("amount", ["0", "150"])
def test_saldo_conferido_deixa_de_ser_cobrado(client, amount):
    assert get(client)["cash_is_set"] is False
    assert client.put("/api/v1/organize/cash", json={"amount": amount}).status_code == 204
    result = get(client)
    assert result["cash_is_set"] is True
    assert Decimal(result["cash"]) == Decimal(amount)
