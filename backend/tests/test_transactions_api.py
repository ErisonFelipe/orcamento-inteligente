"""O que entra ou sai das transações muda o saldo e o patrimônio na mesma hora."""

from decimal import Decimal

API = "/api/v1"


def totals(client):
    projection = client.get(f"{API}/dashboard/projection").json()
    balance = client.get(f"{API}/balance").json()
    return float(projection["current_balance"]), float(balance["net_worth"])


def create_series(client, name="Salário", count=3, type_="income", amount="1000.00"):
    items = [
        {"description": f"{name} ({n}/{count})", "amount": amount, "type": type_, "date": f"2026-{n:02d}-16"}
        for n in range(1, count + 1)
    ]
    response = client.post(f"{API}/transactions/bulk", json={"items": items})
    assert response.status_code == 201
    return [row["id"] for row in response.json()]


def test_create_update_and_delete_change_every_total(client):
    payload = {"description": "Venda", "amount": "300.00", "type": "income", "date": "2026-12-10"}
    tx = client.post(f"{API}/transactions", json=payload).json()
    assert totals(client) == (300, 300)

    client.patch(f"{API}/transactions/{tx['id']}", json={"type": "expense"})
    assert totals(client) == (-300, -300)

    assert client.delete(f"{API}/transactions/{tx['id']}").status_code == 204
    assert totals(client) == (0, 0)


def test_deleting_one_repetition_keeps_the_others(client):
    ids = create_series(client)
    client.delete(f"{API}/transactions/{ids[2]}")
    assert totals(client) == (2000, 2000)


def test_deleting_the_series_clears_every_total(client):
    ids = create_series(client)
    # Mesmo depois de excluir ou alterar uma delas, as que sobraram são a série.
    client.delete(f"{API}/transactions/{ids[2]}")
    client.patch(f"{API}/transactions/{ids[1]}", json={"amount": "1200.00"})

    series = client.get(f"{API}/transactions/{ids[0]}/series").json()
    assert [row["id"] for row in series] == ids[:2]
    assert client.delete(f"{API}/transactions/{ids[0]}?series=true").status_code == 204
    assert totals(client) == (0, 0)


def test_series_does_not_include_other_transactions(client, add):
    ids = create_series(client)
    create_series(client, name="Aluguel recebido")
    create_series(client, type_="expense")
    create_series(client, count=2)
    add("Salário", "50", "income", "2026-12-01")

    series = client.get(f"{API}/transactions/{ids[0]}/series").json()
    assert [row["id"] for row in series] == ids


def test_transaction_outside_a_series_is_alone(client):
    payload = {"description": "Venda", "amount": "300.00", "type": "income", "date": "2026-12-10"}
    tx = client.post(f"{API}/transactions", json=payload).json()
    assert len(client.get(f"{API}/transactions/{tx['id']}/series").json()) == 1
    assert client.get(f"{API}/transactions/999/series").status_code == 404


def test_debt_installments_are_not_a_series(client):
    payload = {
        "name": "Empréstimo", "kind": "liability", "value": "300", "monthly_flow": "-100", "next_due": "2027-01-10",
    }
    assert client.post(f"{API}/balance/items", json=payload).status_code in (200, 201, 204)
    rows = client.get(f"{API}/transactions").json()["items"]
    assert len(rows) == 3
    assert len(client.get(f"{API}/transactions/{rows[0]['id']}/series").json()) == 1


def test_filtro_por_categoria_bate_com_o_inicio(client, add):
    """O início abre esta lista pelo nome da categoria: a soma precisa ser a mesma."""
    add("Aluguel", "1500", "expense", "2026-12-05", "Casa")
    add("Buffet", "900", "expense", "2026-12-06", "Casamento")
    add("Pix", "70", "expense", "2026-12-07")
    add("Entre contas", "500", "expense", "2026-12-08")
    client.post(f"{API}/organize/own-names", json={"name": "Entre contas"})

    def search(text):
        params = {"category": text, "type": "expense", "date_from": "2026-12-01", "date_to": "2026-12-31"}
        body = client.get("/api/v1/transactions", params=params).json()
        return {item["description"] for item in body["items"]}, Decimal(body["total_expense"])

    for item in client.get("/api/v1/dashboard/summary").json()["expenses_by_category"]:
        assert search(item["name"])[1] == Decimal(item["total"])
    assert search("Casa") == ({"Aluguel"}, 1500)
    assert search("Sem categoria") == ({"Pix"}, 70)
    # Parte do nome continua valendo para quem digita.
    assert search("cas") == ({"Aluguel", "Buffet"}, 2400)
    assert search("nada") == (set(), 0)
