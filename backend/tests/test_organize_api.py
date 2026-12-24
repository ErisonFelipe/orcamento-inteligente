from decimal import Decimal

import pytest

from app.models import Category, Transaction
from app.services.description import split

URL = "/api/v1/organize"
SENT = "Transferência enviada pelo Pix - Fulano De Tal - •••.111.222-•• - BANCO X (0001) Agência: 1 Conta: 2-3"


@pytest.mark.parametrize("raw, expected", [
    (SENT, ("Fulano De Tal", "Pix enviado")),
    ("Transferência recebida pelo Pix - LOJA X LTDA - 00.111.222/0001-33 - BANCO Y (0002) Agência: 1", ("LOJA X LTDA", "Pix recebido")),
    ("Transferência enviada pelo Pix ORGAO PUBLICO - 00.111.222/0001-33 - BCO", ("ORGAO PUBLICO", "Pix enviado")),
    ("Compra no débito - PADARIA*CENTRO", ("PADARIA*CENTRO", "Compra no débito")),
    ("Pagamento de boleto efetuado - ESCOLA", ("ESCOLA", "Boleto pago")),
    ("PIX RECEBIDO MARIA", ("MARIA", "Pix recebido")),
    ("Transferência enviada pelo Pix", ("Transferência enviada pelo Pix", None)),
    ("Aluguel (2/12)", ("Aluguel (2/12)", None)),
])
def test_descricao_limpa(raw, expected):
    assert split(raw) == expected


def cash(client):
    return Decimal(client.get("/api/v1/dashboard/projection").json()["current_balance"])


def test_transferencia_para_si_mesmo_nao_e_despesa(client, add):
    add("Salário", "1000", "income", "2026-12-01")
    add(SENT, "300", "expense", "2026-12-02")
    add("Mercado", "50", "expense", "2026-12-03")
    assert client.post(f"{URL}/own-names", json={"name": "  FULANO de  Tal"}).status_code == 204

    assert cash(client) == 650  # o dinheiro saiu desta conta
    listed = client.get("/api/v1/transactions").json()
    assert Decimal(listed["total_expense"]) == 50 and listed["total"] == 3
    assert {t["title"]: t["own_transfer"] for t in listed["items"]} == {
        "Salário": False, "Fulano De Tal": True, "Mercado": False,
    }
    summary = client.get("/api/v1/dashboard/summary").json()
    assert Decimal(summary["month_expense"]) == 50
    assert Decimal(summary["forecast"]["current_expense"]) == 50
    assert [Decimal(m["expense"]) for m in summary["monthly_summary"]] == [50]
    assert Decimal(client.get("/api/v1/budgets?month=12&year=2026").json()["uncategorized_spent"]) == 50
    overview = client.get(URL).json()
    assert overview["own_names"] == [{"name": "fulano de tal", "transactions": 1}]
    assert {g["title"] for g in overview["groups"]} == {"Salário", "Mercado"}

    assert client.delete(f"{URL}/own-names/fulano de tal").status_code == 204
    assert Decimal(client.get("/api/v1/transactions").json()["total_expense"]) == 350
    assert cash(client) == 650


@pytest.mark.parametrize("name", ["", "ana", "%%%%%%", "12345 678"])
def test_recusa_nome_que_casaria_com_tudo(client, name):
    assert client.post(f"{URL}/own-names", json={"name": name}).status_code == 422


def test_categoriza_em_grupo_e_a_importacao_aprende(client, add, db):
    add("x", "1", "expense", "2026-10-01", "Saúde")
    add(SENT, "10", "expense", "2026-12-02")
    add(SENT.replace("Conta: 2-3", "Conta: 9"), "20", "expense", "2026-12-03")
    group = client.get(URL).json()["groups"][0]
    assert (group["title"], group["count"], Decimal(group["total"])) == ("Fulano De Tal", 2, 30)
    category = db.query(Category).one().id
    payload = {"transaction_ids": group["transaction_ids"], "category_id": category}
    assert client.post(f"{URL}/categories", json=payload).status_code == 204
    assert client.get(URL).json()["groups"] == []
    assert client.post(f"{URL}/categories", json={**payload, "category_id": 999}).status_code == 404


def test_corrige_o_saldo_sem_criar_receita(client, add, db):
    add("Mercado", "500", "expense", "2026-12-03")
    for target in ("1234.56", "-10", "0"):
        assert client.put(f"{URL}/cash", json={"amount": target}).status_code == 204
        assert cash(client) == Decimal(target)
    assert db.query(Transaction).count() == 1
    assert [o["label"] for o in client.get("/api/v1/imports/openings").json()] == ["Ajuste de saldo"]


def test_primeiro_mes_pela_metade_fica_fora_da_media(client, add):
    add("Mercado", "10", "expense", "2026-10-25")
    add("Mercado", "900", "expense", "2026-11-10")
    projection = client.get("/api/v1/dashboard/projection").json()
    assert projection["history_months"] == 1
    assert Decimal(projection["average_monthly_net"]) == -900


def test_parcelas_formam_um_grupo_so(client, add):
    add("Notebook (1/2)", "300", "expense", "2026-12-01")
    add("Notebook (2/2)", "300", "expense", "2027-01-01")
    group, = client.get(URL).json()["groups"]
    assert (group["title"], group["count"]) == ("Notebook", 2)
