"""Aporte é transferência: sai da conta, entra no investimento e não muda o patrimônio."""

from decimal import Decimal

import pytest

URL = "/api/v1/investments"


@pytest.fixture(autouse=True)
def salary(add):
    add("Salário", "5000", "income", "2026-11-05")


def invest(client, amount, **extra):
    payload = {"name": "Tesouro", "type": "Renda Fixa", "amount": amount, "date": "2026-12-01", **extra}
    response = client.post(URL, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def summary(client):
    """Saldo em conta e patrimônio líquido."""
    balance = client.get("/api/v1/balance").json()
    cash = next((Decimal(a["value"]) for a in balance["assets"] if a["name"] == "Saldo em conta"), None)
    return cash, Decimal(balance["net_worth"])


def test_aporte_sai_da_conta_sem_mudar_o_patrimonio(client):
    assert summary(client) == (5000, 5000)
    before = client.get("/api/v1/balance").json()

    created = invest(client, "2000")
    assert Decimal(created["from_account"]) == 2000
    assert summary(client) == (3000, 5000)
    after = client.get("/api/v1/balance").json()
    assert after["monthly_expense"] == before["monthly_expense"]

    # Rendimento aumenta o patrimônio, não o saldo.
    client.patch(f"{URL}/{created['id']}", json={"current_value": "2300"})
    assert summary(client) == (3000, 5300)

    client.delete(f"{URL}/{created['id']}")
    assert summary(client) == (5000, 5000)


def test_investimento_anterior_ao_app_nao_mexe_no_saldo(client):
    created = invest(client, "10000", from_account="0")
    assert summary(client) == (5000, 15000)

    # Editar outro campo preserva a origem; nulo volta a ser o aporte inteiro.
    client.patch(f"{URL}/{created['id']}", json={"name": "Tesouro Selic"})
    assert summary(client) == (5000, 15000)
    client.patch(f"{URL}/{created['id']}", json={"amount": "1000", "from_account": "300"})
    assert summary(client) == (4700, 5700)
    client.patch(f"{URL}/{created['id']}", json={"from_account": None})
    assert summary(client) == (4000, 5000)
    client.delete(f"{URL}/{created['id']}")
    assert summary(client) == (5000, 5000)


def test_todas_as_telas_mostram_o_mesmo_saldo(client):
    client.post(f"{URL}/bulk", json={"items": [
        {"name": "A", "type": "Ações", "amount": "1500", "date": "2026-12-01"},
        {"name": "B", "type": "Ações", "amount": "500", "date": "2026-12-01"},
    ]})
    wealth = client.get("/api/v1/dashboard/wealth").json()
    projection = client.get("/api/v1/dashboard/projection").json()
    cashflow = client.get("/api/v1/dashboard/cashflow").json()
    income = client.post("/api/v1/dashboard/simulate-income", json={"simulated_income": "1000"}).json()
    simulation = client.post("/api/v1/simulations", json={"income": "0", "months": 1}).json()
    for value in (
        wealth["current_cash"], projection["current_balance"], cashflow["current_balance"],
        income["current_projection"]["current_balance"], income["simulated_projection"]["current_balance"],
    ):
        assert Decimal(value) == 3000
    assert simulation["months"][0]["current_balance"] == projection["projection"][0]["projected_balance"]


def test_ano_encerrado_so_desconta_aportes_ate_o_fim_dele(client, add):
    add("Salário antigo", "1000", "income", "2025-05-05")
    invest(client, "400", date="2025-06-01")
    invest(client, "300")
    assert Decimal(client.get("/api/v1/dashboard/wealth?year=2025").json()["projected_cash"]) == 600


def test_recusa_transferencia_negativa(client):
    response = client.post(URL, json={
        "name": "X", "type": "Y", "amount": "10", "date": "2026-12-01", "from_account": "-1",
    })
    assert response.status_code == 422


def test_aporte_aguardando_debito_so_mexe_no_saldo_com_a_baixa(client):
    created = invest(client, "2000", from_account="0", pending_debit="2000")
    assert Decimal(created["pending_debit"]) == 2000
    assert summary(client) == (5000, 7000)

    # Editar outro campo não dá baixa sozinho.
    edited = client.patch(f"{URL}/{created['id']}", json={"name": "Tesouro Selic"}).json()
    assert (Decimal(edited["from_account"]), Decimal(edited["pending_debit"])) == (0, 2000)

    settled = client.patch(f"{URL}/{created['id']}", json={"from_account": "2000", "pending_debit": "0"}).json()
    assert (Decimal(settled["from_account"]), Decimal(settled["pending_debit"])) == (2000, 0)
    assert summary(client) == (3000, 5000)

    # Desfazer devolve o saldo e a espera.
    client.patch(f"{URL}/{created['id']}", json={"from_account": "0", "pending_debit": "2000"})
    assert summary(client) == (5000, 7000)


def test_aporte_comum_nao_fica_aguardando(client):
    assert Decimal(invest(client, "100")["pending_debit"]) == 0
    assert Decimal(invest(client, "100", from_account="0")["pending_debit"]) == 0
    partial = invest(client, "100", pending_debit="30")
    assert (Decimal(partial["from_account"]), Decimal(partial["pending_debit"])) == (70, 30)


def test_recusa_debito_pendente_negativo(client):
    response = client.post(URL, json={
        "name": "X", "type": "Y", "amount": "10", "date": "2026-12-01", "pending_debit": "-1",
    })
    assert response.status_code == 422
