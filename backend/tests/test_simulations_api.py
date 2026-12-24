"""Hoje, nos testes, é 10/12/2026 (veja conftest.py)."""

from decimal import Decimal

import pytest

from app.models import Category, Transaction
from app.schemas.simulation import Purchase
from app.services.simulation import installment_amount

URL = "/api/v1/simulations"


@pytest.fixture
def ids(add, db):
    for month in (9, 10, 11, 12):
        add("Salário", "5000", "income", f"2026-{month:02d}-05")
        add("Aluguel", "1500", "expense", f"2026-{month:02d}-05", "Moradia")
    for month in (9, 10, 11):
        for day in (2, 9, 16, 23):
            add("iFood", "100", "expense", f"2026-{month:02d}-{day:02d}", "Delivery")
    return {c.name: c.id for c in db.query(Category)}


def simulate(client, **payload):
    response = client.post(URL, json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_sem_mudancas_os_cenarios_sao_iguais_a_projecao(client, ids):
    result = simulate(client)
    projection = client.get("/api/v1/dashboard/projection").json()["projection"]
    assert [m["current_balance"] for m in result["months"]] == [m["projected_balance"] for m in projection]
    assert all(m["current_balance"] == m["simulated_balance"] for m in result["months"])
    assert Decimal(result["final_difference"]) == 0


def test_cortar_vinte_por_cento_do_delivery(client, ids):
    result = simulate(client, cuts=[{"category_id": ids["Delivery"], "percent": 20}])
    # 20% de R$ 400 por mês, durante 12 meses.
    assert Decimal(result["cuts_savings"]) == Decimal(result["final_difference"]) == 960


def test_corte_nao_reduz_parcela_contratada(client, add, ids):
    add("Fritadeira (1/2)", "300", "expense", "2026-12-05", "Delivery")
    add("Fritadeira (2/2)", "300", "expense", "2027-01-05", "Delivery")
    result = simulate(client, cuts=[{"category_id": ids["Delivery"], "percent": 100}])
    assert Decimal(result["cuts_savings"]) == 4800


def test_compra_parcelada_sem_juros(client, ids):
    result = simulate(client, months=4, purchase={"price": "1200", "down_payment": "200", "installments": 2})
    assert Decimal(result["installment_amount"]) == 500
    assert Decimal(result["total_interest"]) == 0
    differences = [Decimal(m["simulated_balance"]) - Decimal(m["current_balance"]) for m in result["months"]]
    assert differences == [-200, -700, -1200, -1200]


def test_financiamento_usa_tabela_price():
    purchase = Purchase(price="50000", down_payment="10000", installments=48, monthly_interest="1.5")
    # Conferido com a fórmula PGTO de planilhas: PGTO(1,5%; 48; -40000).
    assert installment_amount(purchase) == Decimal("1175.00")


def test_financiamento_avisa_quando_o_saldo_fica_negativo(client, ids):
    result = simulate(client, purchase={
        "price": "80000", "down_payment": "30000", "installments": 48,
        "monthly_interest": "1.5", "monthly_cost": "600",
    })
    assert result["first_negative_month"] == "2027-01"
    assert Decimal(result["lowest_balance"]) < 0
    assert Decimal(result["total_interest"]) > 0


def test_combina_renda_e_corte(client, ids):
    result = simulate(client, months=1, income="6000", cuts=[{"category_id": ids["Delivery"], "percent": 50}])
    assert Decimal(result["final_difference"]) == 1200


def test_simular_nao_grava_nada(client, ids, db):
    before = db.query(Transaction).count()
    simulate(client, income="1", purchase={"price": "100"})
    assert db.query(Transaction).count() == before


@pytest.mark.parametrize("payload", [
    {"months": 0}, {"months": 61}, {"income": "-1"},
    {"cuts": [{"category_id": 1, "percent": 101}]},
    {"cuts": [{"category_id": 1, "percent": 10}, {"category_id": 1, "percent": 20}]},
    {"purchase": {"price": "100", "down_payment": "200"}},
    {"purchase": {"price": "100", "installments": 0}},
])
def test_recusa_dados_invalidos(client, payload):
    assert client.post(URL, json=payload).status_code == 422


def test_categoria_inexistente(client):
    assert client.post(URL, json={"cuts": [{"category_id": 999, "percent": 10}]}).status_code == 404


def test_sugestao_ignora_conta_fixa_e_bate_com_a_simulacao(client, ids):
    suggestions = client.get(f"{URL}/suggestions").json()
    assert [s["category_name"] for s in suggestions] == ["Delivery"]
    result = simulate(client, cuts=[{"category_id": ids["Delivery"], "percent": suggestions[0]["percent"]}])
    assert suggestions[0]["yearly_savings"] == result["cuts_savings"]


def test_sem_gastos_nao_ha_sugestao(client):
    assert client.get(f"{URL}/suggestions").json() == []
