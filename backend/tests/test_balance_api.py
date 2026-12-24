"""Hoje, nos testes, é 10/12/2026 (veja conftest.py)."""

from decimal import Decimal

import pytest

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
        "name": "Tesouro", "type": "Renda Fixa", "amount": "10000", "current_value": "11000", "date": "2026-10-01",
    })
    create(client, "asset", "Apartamento alugado", "200000", "1200")
    create(client, "asset", "Carro", "40000", "-900")
    create(client, "liability", "Financiamento", "150000", "-1800")

    result = get(client)
    assert lines(result, "assets") == {
        "Saldo em conta": 5500, "Investimentos": 11000, "Apartamento alugado": 200000, "Carro": 40000,
    }
    # As duas parcelas futuras do notebook são dívida; a já paga, não.
    assert lines(result, "liabilities") == {"Parcelas a vencer": 1000, "Financiamento": 150000}
    assert Decimal(result["total_assets"]) - Decimal(result["total_liabilities"]) == Decimal(result["net_worth"]) == 105500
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
