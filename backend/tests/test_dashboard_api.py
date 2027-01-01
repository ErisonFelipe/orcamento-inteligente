from decimal import Decimal

import pytest

BASE = "/api/v1/dashboard"


def get(client, path, **params):
    response = client.get(f"{BASE}/{path}", params=params)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def scenario(add):
    """Salário em série até ago/2027 e aluguel, com hoje = 10/12/2026."""
    for i in range(12):
        year, month = divmod(2026 * 12 + 8 + i, 12)
        add(f"Salário ({i + 1}/12)", "5000", "income", f"{year}-{month + 1:02d}-05")
    for month in (9, 10, 11, 12):
        add("Aluguel", "1500", "expense", f"2026-{month:02d}-05", "Moradia")


def test_todas_as_telas_mostram_a_mesma_previsao(client, scenario):
    projection = get(client, "projection")["projection"]
    cashflow = get(client, "cashflow", months=12)["forecast"]
    wealth = get(client, "wealth", year=2027)

    assert Decimal(projection[0]["projected_income"]) == 5000
    assert [m["balance"] for m in cashflow] == [m["projected_balance"] for m in projection]
    assert wealth["projected_cash"] == projection[-1]["projected_balance"]
    assert Decimal(wealth["projected_annual_income"]) == 60000
    assert Decimal(wealth["projected_annual_expense"]) == 18000


def test_ano_atual_nao_infla_a_receita_anual(client, scenario):
    wealth = get(client, "wealth")
    assert wealth["year"] == 2026
    assert Decimal(wealth["projected_annual_income"]) == 20000
    assert Decimal(wealth["projected_annual_expense"]) == 6000


def test_ano_encerrado_mostra_o_saldo_daquele_ano(client, add):
    add("Bônus", "1000", "income", "2025-06-01")
    add("Bônus", "500", "income", "2026-06-01")
    assert Decimal(get(client, "wealth", year=2025)["projected_cash"]) == 1000


def test_simulacao_troca_o_salario(client, scenario):
    response = client.post(f"{BASE}/simulate-income", json={"simulated_income": 3000})
    body = response.json()
    first = body["simulated_projection"]["projection"][0]
    assert Decimal(first["projected_income"]) == 3000
    assert Decimal(body["current_projection"]["projection"][0]["projected_income"]) == 5000


def test_simulacao_recusa_renda_negativa(client):
    response = client.post(f"{BASE}/simulate-income", json={"simulated_income": -1})
    assert response.status_code == 422


def test_fechamento_do_mes(client, scenario, add):
    add("Dentista", "400", "expense", "2026-12-20")
    summary = get(client, "summary", month=12, year=2026)
    # Aluguel pago no dia 5 não é multiplicado pelos dias do mês.
    assert Decimal(summary["forecast"]["current_expense"]) == 1500
    assert Decimal(summary["forecast"]["projected_expense"]) == 1900
    assert Decimal(summary["forecast"]["projected_balance"]) == 3100
    assert Decimal(summary["month_income"]) == 5000
    assert Decimal(summary["month_expense"]) == 1900


def test_investimento_nao_aparece_como_despesa(client, scenario):
    client.post("/api/v1/investments", json={
        "name": "Tesouro", "type": "Renda Fixa", "amount": "10000", "date": "2026-12-01",
    })
    summary = get(client, "summary", month=12, year=2026)
    assert Decimal(summary["total_invested"]) == 10000
    assert [c["name"] for c in summary["expenses_by_category"]] == ["Moradia"]


def test_mes_em_andamento_compara_o_mesmo_periodo(client, add):
    add("Mercado A", "300", "expense", "2026-11-05", "Mercado")
    add("Mercado B", "700", "expense", "2026-11-25", "Mercado")
    add("Mercado C", "450", "expense", "2026-12-08", "Mercado")

    insight = get(client, "insights", month=12, year=2026)["insights"][0]
    assert insight["type"] == "warning"
    assert "50% a mais" in insight["description"]
    assert "mesmo período do mês passado" in insight["description"]

    increase = get(client, "expense-increases", month=12, year=2026)["increases"][0]
    assert Decimal(increase["difference"]) == 150


def test_mes_encerrado_compara_o_mes_inteiro(client, add):
    add("Mercado", "300", "expense", "2026-10-30", "Mercado")
    add("Mercado", "600", "expense", "2026-11-28", "Mercado")
    increase = get(client, "expense-increases", month=11, year=2026)["increases"][0]
    assert Decimal(increase["difference"]) == 300


def test_recorrentes_ignoram_lancamentos_futuros(client, add):
    for day in ("2026-11-05", "2026-12-05", "2027-01-05"):
        add("Aluguel", "1500", "expense", day)
    expense = get(client, "recurring-expenses")["expenses"][0]
    assert expense["next_estimated_date"] == "2027-01-05"


def test_recorrentes_somam_as_compras_do_mes(client, add):
    for month in (10, 11):
        for day in (3, 10, 17, 24):
            add("Mercado", "200", "expense", f"2026-{month}-{day:02d}")
    recurring = get(client, "recurring-expenses")
    assert Decimal(recurring["total_monthly"]) == 800


def month(client, **params):
    summary = get(client, "summary", **params)
    return {
        part: summary[part] and (Decimal(summary[part]["income"]), Decimal(summary[part]["expense"]))
        for part in ("done", "left", "previous")
    }


def test_o_que_esta_agendado_nao_conta_como_acontecido(client, add):
    add("Salário", "4962", "income", "2026-12-20")
    add("Parcela (1/2)", "2382.77", "expense", "2026-12-15")
    assert month(client) == {"done": (0, 0), "left": (4962, Decimal("2382.77")), "previous": None}


def test_o_que_falta_no_mes_inclui_os_habitos(client, add):
    for m in (9, 10, 11):
        add("Salário", "5000", "income", f"2026-{m:02d}-20")
        add("Aluguel", "1500", "expense", f"2026-{m:02d}-05")
    add("Aluguel", "1800", "expense", "2026-12-05")
    add("Seguro (1/2)", "100", "expense", "2026-12-28")
    # O salário ainda não foi lançado em dezembro, mas costuma cair no dia 20.
    assert month(client) == {"done": (0, 1800), "left": (5000, 100), "previous": (0, 1500)}
    balance = client.get("/api/v1/balance").json()
    assert Decimal(balance["month_income_left"]) == 5000


def test_sem_mes_completo_nao_estima_o_resto_do_mes(client, add):
    add("Mercado", "300", "expense", "2026-12-02")
    add("Mercado", "300", "expense", "2026-12-09")
    assert month(client)["left"] == (0, 0)


def test_compara_com_o_mesmo_periodo_do_mes_anterior(client, add):
    add("Mercado", "100", "expense", "2026-10-03")
    add("Mercado", "200", "expense", "2026-11-10")
    add("Mercado", "900", "expense", "2026-11-11")
    add("Mercado", "300", "expense", "2026-12-10")
    assert month(client)["previous"] == (0, 200)
    # Mês encerrado: inteiro contra inteiro, sem nada pela frente.
    assert month(client, month=11, year=2026) == {"done": (0, 1100), "left": (0, 0), "previous": (0, 100)}
    # Setembro não tem registros para comparar.
    assert month(client, month=10, year=2026)["previous"] is None


def test_mes_futuro_so_tem_o_que_esta_lancado(client, add):
    add("Parcela (2/2)", "50", "expense", "2027-01-15")
    assert month(client, month=1, year=2027) == {"done": (0, 0), "left": (0, 50), "previous": None}
