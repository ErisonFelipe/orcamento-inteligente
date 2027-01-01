"""Ações em massa e o que o Desfazer precisa devolver."""

import json

API = "/api/v1/transactions"


def rows(client):
    items = client.get(API, params={"limit": 200}).json()["items"]
    return sorted(({k: v for k, v in i.items() if k != "updated_at"} for i in items), key=lambda i: i["id"])


def act(client, action, ids, **body):
    response = client.post(f"{API}/actions/{action}", json={"ids": ids, **body})
    assert response.status_code == 200, response.text
    return response.json()


def undo(client, result):
    assert client.post(f"{API}/undo/{result['undo_id']}").status_code == 204


def debts(client):
    return json.dumps(client.get("/api/v1/balance").json()["liabilities"], sort_keys=True)


def create_debt(client):
    client.post("/api/v1/balance/items", json={
        "name": "Empréstimo", "kind": "liability", "value": "300", "monthly_flow": "-100", "next_due": "2027-01-10",
    })


def test_excluir_e_desfazer(client, add):
    add("Mercado", "10", "expense", "2026-12-01", "Comida")
    add("Aluguel", "20", "expense", "2026-12-02")
    add("Fica", "30", "expense", "2026-12-03")
    before = rows(client)
    result = act(client, "delete", [before[0]["id"], before[1]["id"], 999])
    assert result["count"] == 2
    assert [r["description"] for r in rows(client)] == ["Fica"]
    undo(client, result)
    assert rows(client) == before
    # Só dá para desfazer uma vez.
    assert client.post(f"{API}/undo/{result['undo_id']}").status_code == 404


def test_desfazer_devolve_a_ligacao_com_o_extrato(client):
    item = {
        "external_id": "a" * 64, "account_id": "b" * 64, "description": "Padaria",
        "amount": "10", "type": "expense", "date": "2026-12-01",
    }
    send = lambda: client.post("/api/v1/imports", json={"items": [item]}).json()
    send()
    result = act(client, "delete", [rows(client)[0]["id"]])
    undo(client, result)
    assert send() == {"created": 0, "skipped": 1}

    # Importado de novo antes de desfazer: não pode duplicar.
    result = act(client, "delete", [rows(client)[0]["id"]])
    assert send()["created"] == 1
    undo(client, result)
    assert len(rows(client)) == 1


def test_desfazer_sem_a_categoria_que_foi_excluida(client, add):
    add("Mercado", "10", "expense", "2026-12-01", "Comida")
    tx = rows(client)[0]
    result = act(client, "delete", [tx["id"]])
    assert client.delete(f"/api/v1/categories/{tx['category_id']}").status_code == 204
    undo(client, result)
    assert rows(client)[0]["category_id"] is None


def test_excluir_tudo_pode_ser_desfeito(client, add):
    add("Salário", "1000", "income", "2026-12-01")
    create_debt(client)
    act(client, "pay", [r["id"] for r in rows(client) if r["date"] == "2027-01-10"])
    before, owed = rows(client), debts(client)
    result = client.delete(f"{API}/clear-all").json()
    assert result["count"] == 4 and rows(client) == []
    undo(client, result)
    assert rows(client) == before
    assert debts(client) == owed


def test_mudar_categoria_e_conta(client, add):
    add("A", "10", "expense", "2026-12-01", "Comida")
    add("B", "10", "expense", "2026-12-01")
    before = rows(client)
    category = before[0]["category_id"]
    ids = [r["id"] for r in before]
    result = act(client, "update", ids, category_id=category, account="Nubank")
    assert {(r["category_id"], r["account"]) for r in rows(client)} == {(category, "Nubank")}
    # Repetir a mesma mudança não faz nada.
    assert act(client, "update", ids, account="Nubank") == {"count": 0, "undo_id": None}
    undo(client, result)
    assert rows(client) == before
    assert client.post(f"{API}/actions/update", json={"ids": ids, "category_id": 999}).status_code == 404


def test_marcar_como_paga_traz_para_hoje(client, add):
    add("Ontem", "10", "expense", "2026-12-09")
    create_debt(client)
    before, owed = rows(client), debts(client)
    result = act(client, "pay", [r["id"] for r in before if r["date"] <= "2027-01-31"])
    assert result["count"] == 1
    assert {r["description"]: r["date"] for r in rows(client)}["Empréstimo (1/3)"] == "2026-12-10"
    assert debts(client) != owed
    undo(client, result)
    assert (rows(client), debts(client)) == (before, owed)


def test_repetir_nos_proximos_meses(client, add):
    add("Aluguel", "1500", "expense", "2026-10-31", "Casa")
    add("Internet", "100", "expense", "2026-12-20")
    add("Internet", "100", "expense", "2027-02-20")
    add("Sofá (1/2)", "100", "expense", "2026-12-20")
    before = rows(client)
    result = act(client, "repeat", [r["id"] for r in before], months=3)
    created = {(r["description"], r["date"]) for r in rows(client)} - {(r["description"], r["date"]) for r in before}
    # Nada no passado, nada em dobro, e parcela não se repete.
    assert created == {
        ("Aluguel", "2026-12-31"), ("Aluguel", "2027-01-31"), ("Aluguel", "2027-02-28"),
        ("Internet", "2027-01-20"), ("Internet", "2027-03-20"), ("Internet", "2027-04-20"), ("Internet", "2027-05-20"),
    }
    assert result["count"] == 7
    # Conta que se repete não é dívida.
    assert "Parcelas a vencer" in debts(client) and '"100.00"' in debts(client)
    undo(client, result)
    assert rows(client) == before
