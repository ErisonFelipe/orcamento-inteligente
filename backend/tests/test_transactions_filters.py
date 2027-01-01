"""Filtros, ordenação, parcelas e exportação da lista de transações."""

from datetime import date
from decimal import Decimal

import pytest

from app.api.v1.endpoints.dashboard import get_today
from app.main import app
from app.services import ofx

API = "/api/v1/transactions"


@pytest.fixture
def sample(client, add):
    add("Aluguel", "1500", "expense", "2026-12-05", "Casa")
    add("Mercado 100%", "300", "expense", "2026-12-05", "Comida")
    add("Transferência enviada pelo Pix - LOJA X - 00.000.000/0001-00 - BANCO Y (0000)", "50", "expense", "2026-12-08")
    add("Salário", "4000", "income", "2026-12-08", "Renda")
    add("Academia", "90", "expense", "2026-12-20", "Saúde")
    return client


def search(client, **params):
    body = client.get(API, params=params).json()
    return [item["title"] for item in body["items"]], body


@pytest.mark.parametrize("params, expected", [
    ({"q": "merc"}, {"Mercado 100%"}),
    ({"q": "100%"}, {"Mercado 100%"}),
    ({"q": "%"}, {"Mercado 100%"}),
    ({"category": ["Casa", "Comida"]}, {"Aluguel", "Mercado 100%"}),
    ({"category": ["Casa", "Sem categoria"]}, {"Aluguel", "LOJA X"}),
    ({"category_not": ["Casa", "Comida"]}, {"LOJA X", "Salário", "Academia"}),
    ({"category_not": ["Sem categoria"], "type": "expense"}, {"Aluguel", "Mercado 100%", "Academia"}),
    ({"payment": ["pix"]}, {"LOJA X"}),
    ({"payment": ["boleto"]}, set()),
    ({"status": "planned"}, {"Academia"}),
    ({"status": "paid", "amount_min": "1000"}, {"Aluguel", "Salário"}),
    ({"amount_min": "50", "amount_max": "90"}, {"LOJA X", "Academia"}),
])
def test_filtros(sample, params, expected):
    titles, body = search(sample, **params)
    assert set(titles) == expected
    assert body["total"] == len(expected)
    assert len(sample.get(f"{API}/ids", params=params).json()) == len(expected)


def test_totais_seguem_os_filtros(sample):
    _, body = search(sample, category_not=["Casa"])
    assert (Decimal(body["total_income"]), Decimal(body["total_expense"])) == (4000, 440)


def test_total_do_dia_conta_a_outra_pagina(sample):
    titles, body = search(sample, date_to="2026-12-05", limit=1)
    assert len(titles) == 1
    assert {day: Decimal(total) for day, total in body["day_totals"].items()} == {"2026-12-05": -1800}


@pytest.mark.parametrize("sort, expected", [
    ("date_asc", ["Aluguel", "Mercado 100%", "LOJA X", "Salário", "Academia"]),
    ("amount_desc", ["Salário", "Aluguel", "Mercado 100%", "Academia", "LOJA X"]),
    ("amount_asc", ["LOJA X", "Academia", "Mercado 100%", "Aluguel", "Salário"]),
    ("category", ["Aluguel", "Mercado 100%", "Salário", "Academia", "LOJA X"]),
    ("description", ["Academia", "Aluguel", "Mercado 100%", "Salário", "LOJA X"]),
])
def test_ordem(sample, sort, expected):
    assert search(sample, sort=sort)[0] == expected


def test_filtro_por_conta(sample):
    ids = sample.get(f"{API}/ids", params={"q": "Aluguel"}).json()
    sample.post(f"{API}/actions/update", json={"ids": ids, "account": "  Nubank PJ "})
    assert sample.get(f"{API}/accounts").json() == ["Nubank PJ"]
    assert search(sample, account=["Nubank PJ"])[0] == ["Aluguel"]
    assert search(sample, account=[""])[1]["total"] == 4
    assert search(sample, account=["", "Nubank PJ"])[1]["total"] == 5


def test_resumo_das_parcelas(client):
    items = [
        {"description": f"Celular ({n}/3)", "amount": "100", "type": "expense", "date": f"{2026 + n // 3}-{(10 + n) % 12 or 12:02d}-09"}
        for n in range(1, 4)
    ]
    client.post(f"{API}/bulk", json={"items": items})
    _, body = search(client, sort="date_asc")
    first = body["items"][0]
    summary = first["installment"]
    assert {k: summary[k] for k in ("number", "count", "launched", "paid_count", "next_due", "last_due")} == {
        "number": 1, "count": 3, "launched": 3, "paid_count": 2, "next_due": "2027-01-09", "last_due": "2027-01-09",
    }
    assert (Decimal(summary["total"]), Decimal(summary["paid"]), Decimal(summary["remaining"])) == (300, 200, 100)
    assert search(client, series=first["id"])[1]["total"] == 3
    assert search(client, series=999)[1]["total"] == 0


def test_resumo_das_parcelas_de_divida(client):
    client.post("/api/v1/balance/items", json={
        "name": "Empréstimo", "kind": "liability", "value": "300", "monthly_flow": "-100", "next_due": "2027-01-10",
    })
    _, body = search(client, sort="date_asc")
    assert [i["installment"]["number"] for i in body["items"]] == [1, 2, 3]
    assert Decimal(body["items"][0]["installment"]["remaining"]) == 300
    assert search(client, series=body["items"][0]["id"])[1]["total"] == 3


def test_exporta_csv(sample, add):
    add("=1+1", "10", "expense", "2026-12-01")
    ids = sample.get(f"{API}/ids").json()
    text = sample.post(f"{API}/export", json={"ids": ids, "format": "csv"}).content.decode("utf-8-sig")
    lines = text.splitlines()
    assert lines[0] == "Data;Descrição;Categoria;Conta;Tipo;Valor;Situação"
    assert "20/12/2026;Academia;Saúde;;Despesa;-90,00;Previsto" in lines
    assert "08/12/2026;Salário;Renda;;Receita;4000,00;Efetivado" in lines
    assert lines[-1].startswith("01/12/2026;'=1+1;")


def test_ofx_exportado_pode_ser_lido_de_volta(sample, add):
    add("Café & <bar>", "7.50", "expense", "2026-12-02")
    ids = sample.get(f"{API}/ids").json()
    content = sample.post(f"{API}/export", json={"ids": ids, "format": "ofx"}).content
    entries = [entry for statement in ofx.parse(content) for entry in statement.entries]
    assert len(entries) == 6
    cafe = next(e for e in entries if e.date == date(2026, 12, 2))
    assert (cafe.description, cafe.amount, cafe.type.value) == ("Café & <bar>", Decimal("7.50"), "expense")


def test_importacao_guarda_a_conta(client):
    item = {
        "external_id": "a" * 64, "account_id": "b" * 64, "account": "Santander", "description": "Padaria",
        "amount": "10", "type": "expense", "date": "2026-12-01",
    }
    assert client.post("/api/v1/imports", json={"items": [item]}).status_code == 201
    assert client.get(f"{API}/accounts").json() == ["Santander"]
