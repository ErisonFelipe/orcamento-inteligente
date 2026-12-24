"""Hoje, nos testes, é 10/12/2026 (veja conftest.py)."""

from decimal import Decimal

import pytest

from app.models import Budget, Category

URL = "/api/v1/budgets"


@pytest.fixture
def market(add, db):
    """R$ 800 por mês de mercado, em quatro compras, de setembro a novembro."""
    for month in (9, 10, 11):
        for day in (2, 9, 16, 23):
            add("Mercado", "200", "expense", f"2026-{month:02d}-{day:02d}", "Mercado")
    return db.query(Category).filter_by(name="Mercado").one().id


def overview(client, month=12, year=2026):
    response = client.get(URL, params={"month": month, "year": year})
    assert response.status_code == 200, response.text
    return response.json()


def item(client, name="Mercado", **params):
    return next(i for i in overview(client, **params)["items"] if i["category_name"] == name)


def set_limit(client, category_id, value):
    response = client.put(f"{URL}/{category_id}", json={"monthly_limit": value})
    assert response.status_code == 204, response.text


def test_sem_limite_sugere_corte_de_dez_por_cento(client, market):
    result = item(client)
    assert result["status"] == "no_limit"
    assert result["monthly_limit"] is None
    assert Decimal(result["average"]) == 800
    assert Decimal(result["suggested_limit"]) == 720


def test_conta_fixa_nao_recebe_sugestao_de_corte(client, add):
    for month in (9, 10, 11):
        add("Aluguel", "1500", "expense", f"2026-{month:02d}-05", "Moradia")
    assert Decimal(item(client, "Moradia")["suggested_limit"]) == 1500


def test_sem_mes_completo_nao_ha_sugestao(client, add):
    add("Mercado", "200", "expense", "2026-12-02", "Mercado")
    assert item(client)["suggested_limit"] is None


def test_compra_unica_nao_vira_gasto_mensal(client, add, market):
    add("Geladeira", "3000", "expense", "2026-11-10", "Casa")
    assert Decimal(item(client, "Casa")["average"]) == 1000


def test_define_altera_e_remove_o_limite(client, market, db):
    set_limit(client, market, "700")
    set_limit(client, market, "650.50")
    assert Decimal(item(client)["monthly_limit"]) == Decimal("650.50")
    assert db.query(Budget).count() == 1

    assert client.delete(f"{URL}/{market}").status_code == 204
    assert item(client)["monthly_limit"] is None


@pytest.mark.parametrize("value", ["0", "-10", "10.999", "abc"])
def test_recusa_limite_invalido(client, market, value):
    assert client.put(f"{URL}/{market}", json={"monthly_limit": value}).status_code == 422


def test_categoria_inexistente(client):
    assert client.put(f"{URL}/999", json={"monthly_limit": "10"}).status_code == 404


def test_dentro_do_limite(client, add, market):
    add("Mercado", "200", "expense", "2026-12-02", "Mercado")
    set_limit(client, market, "1000")
    result = item(client)
    assert result["status"] == "ok"
    # 200 gastos + 21/31 do hábito de 800.
    assert Decimal(result["projected"]) == Decimal("741.94")


def test_avisa_antes_de_estourar(client, add, market):
    add("Mercado", "200", "expense", "2026-12-02", "Mercado")
    set_limit(client, market, "700")
    result = item(client)
    assert Decimal(result["spent"]) == 200
    assert result["status"] == "warning"


def test_limite_estourado(client, add, market):
    add("Mercado", "750", "expense", "2026-12-02", "Mercado")
    set_limit(client, market, "700")
    assert item(client)["status"] == "exceeded"


def test_mes_encerrado_usa_so_o_registrado(client, market):
    set_limit(client, market, "900")
    result = item(client, month=11)
    assert Decimal(result["spent"]) == Decimal(result["projected"]) == 800


def test_mes_futuro_mostra_previsao_sem_gasto(client, market):
    result = item(client, month=2, year=2027)
    assert Decimal(result["spent"]) == 0
    assert Decimal(result["projected"]) == 800


def test_totais_so_contam_categorias_com_limite(client, add, market):
    add("Mercado", "200", "expense", "2026-12-02", "Mercado")
    add("Cinema", "50", "expense", "2026-12-03", "Lazer")
    add("Sei lá", "30", "expense", "2026-12-04")
    set_limit(client, market, "700")
    result = overview(client)
    assert Decimal(result["total_limit"]) == 700
    assert Decimal(result["total_spent"]) == 200
    assert Decimal(result["uncategorized_spent"]) == 30
    assert result["items"][0]["category_name"] == "Mercado"


def test_conta_paga_no_valor_do_limite_nao_gera_alerta(client, add, db):
    for month in (9, 10, 11, 12):
        add("Aluguel", "1500", "expense", f"2026-{month:02d}-05", "Moradia")
    set_limit(client, db.query(Category).one().id, "1500")
    assert item(client, "Moradia")["status"] == "ok"
