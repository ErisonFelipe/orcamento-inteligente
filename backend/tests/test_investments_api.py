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


def value(item, field):
    return Decimal(item[field])


def listing(client):
    return {item["name"]: item for item in client.get(URL).json()}


def move(client, item, expected=204, **data):
    payload = {"date": "2026-12-10", "route": "account", **data}
    response = client.post(f"{URL}/{item['id']}/events", json=payload)
    assert response.status_code == expected, response.text
    return response


def undo_last(client, item, expected=204):
    event = client.get(f"{URL}/{item['id']}/events").json()[0]
    response = client.delete(f"{URL}/{item['id']}/events/{event['id']}")
    assert response.status_code == expected, response.text


def aporte(client, amount, items, origin="debited", expected=204):
    response = client.post(f"{URL}/aportes", json={
        "date": "2026-12-02", "amount": amount, "origin": origin,
        "items": [{"type": "Ações", **item} for item in items],
    })
    assert response.status_code == expected, response.text
    return response


def test_aportar_mais_soma_ao_custo_e_atualiza_o_preco_medio(client):
    stock = invest(client, "300", name="AAAA3", type="Ações", quantity="10")
    client.patch(f"{URL}/{stock['id']}", json={"current_value": "350"})
    move(client, stock, kind="contribution", amount="200", quantity="5")
    after = listing(client)["AAAA3"]
    assert [value(after, f) for f in ("amount", "current_value", "quantity", "opening_amount")] == [500, 550, 15, 300]
    assert summary(client) == (4500, 5050)

    move(client, stock, expected=409, kind="contribution", amount="10")
    undo_last(client, stock)
    assert value(listing(client)["AAAA3"], "quantity") == 10
    assert summary(client) == (4700, 5050)


def test_aporte_posterior_aguardando_so_sai_com_a_baixa(client):
    item = invest(client, "300")
    move(client, item, kind="contribution", amount="200", route="pending")
    after = listing(client)["Tesouro"]
    assert (value(after, "from_account"), value(after, "pending_debit")) == (300, 200)
    assert summary(client)[0] == 4700
    client.patch(f"{URL}/{item['id']}", json={"from_account": "500", "pending_debit": "0"})
    assert summary(client)[0] == 4500
    # Desfazer depois da baixa devolve o dinheiro à conta.
    undo_last(client, item)
    assert summary(client) == (4700, 5000)


def test_venda_parcial_separa_custo_e_lucro(client):
    stock = invest(client, "300", name="AAAA3", type="Ações", quantity="10")
    client.patch(f"{URL}/{stock['id']}", json={"current_value": "400"})
    move(client, stock, kind="withdrawal", amount="170", quantity="4")
    after = listing(client)["AAAA3"]
    assert [value(after, f) for f in ("amount", "current_value", "quantity", "realized_profit", "sold_cost")] == [
        180, 240, 6, 50, 120,
    ]
    assert summary(client) == (4870, 5110)
    move(client, stock, expected=409, kind="withdrawal", amount="1", quantity="7")
    undo_last(client, stock)
    assert summary(client) == (4700, 5100)


def test_resgate_total_encerra_sem_perder_o_dinheiro(client):
    item = invest(client, "300")
    move(client, item, expected=409, kind="withdrawal", amount="310")
    move(client, item, kind="withdrawal", amount="310", everything=True)
    after = listing(client)["Tesouro"]
    assert (value(after, "amount"), value(after, "realized_profit")) == (0, 10)
    assert summary(client) == (5010, 5010)
    client.delete(f"{URL}/{item['id']}")
    assert summary(client) == (5000, 5000)


@pytest.mark.parametrize("route, cash, net_worth, realized", [
    ("account", 4712, 5012, 12), ("none", 4700, 5000, 12), ("position", 4700, 5012, 0), ("cash", 4700, 5012, 12),
])
def test_provento_vai_para_onde_a_pessoa_diz(client, route, cash, net_worth, realized):
    item = invest(client, "300")
    move(client, item, kind="income", amount="12", route=route)
    assert summary(client) == (cash, net_worth)
    assert value(listing(client)["Tesouro"], "realized_profit") == realized
    undo_last(client, item)
    assert summary(client) == (4700, 5000)


def test_aporte_com_sobra_e_depois_com_o_caixa(client):
    aporte(client, "100", [{"name": "A", "amount": "60"}, {"name": "B", "amount": "33.33"}])
    items = listing(client)
    assert value(items["Caixa (Não alocado)"], "amount") == Decimal("6.67")
    assert summary(client) == (4900, 5000)

    # Só o que falta sai do caixa, que não desconta da conta outra vez.
    aporte(client, "10", [{"name": "C", "amount": "15", "quantity": "3"}])
    items = listing(client)
    assert value(items["Caixa (Não alocado)"], "amount") == Decimal("1.67")
    assert (value(items["C"], "amount"), value(items["C"], "quantity")) == (15, 3)
    assert summary(client) == (4890, 5000)

    aporte(client, "0", [{"name": "D", "amount": "5"}], expected=409)
    assert "D" not in listing(client)

    # Excluir devolve ao caixa o que veio dele, e à conta o resto.
    assert client.delete(f"{URL}/{items['Caixa (Não alocado)']['id']}").status_code == 409
    client.delete(f"{URL}/{items['C']['id']}")
    assert value(listing(client)["Caixa (Não alocado)"], "amount") == Decimal("6.67")
    assert summary(client) == (4900, 5000)


def test_caixa_aguardando_leva_a_espera_para_o_ativo(client):
    aporte(client, "50", [{"name": "A", "amount": "40"}], origin="pending")
    aporte(client, "0", [{"name": "B", "amount": "10"}])
    items = listing(client)
    assert [value(items[n], "pending_debit") for n in ("A", "B", "Caixa (Não alocado)")] == [40, 10, 0]
    assert summary(client) == (5000, 5050)

    # Com a baixa dada, excluir devolve o valor ao caixa sem perder o débito.
    client.patch(f"{URL}/{items['B']['id']}", json={"from_account": "10", "pending_debit": "0"})
    assert summary(client) == (4990, 5040)
    client.delete(f"{URL}/{items['B']['id']}")
    cash = listing(client)["Caixa (Não alocado)"]
    assert (value(cash, "amount"), value(cash, "from_account"), value(cash, "pending_debit")) == (10, 10, 0)
    assert summary(client) == (4990, 5040)


def test_venda_para_o_caixa_e_desfazer_depois_de_usado(client):
    item = invest(client, "300")
    move(client, item, kind="withdrawal", amount="100", route="cash")
    assert summary(client) == (4700, 5000)
    aporte(client, "0", [{"name": "B", "amount": "80"}])
    undo_last(client, item, expected=409)
    assert client.delete(f"{URL}/{item['id']}").status_code == 409
    assert summary(client) == (4700, 5000)
    items = listing(client)
    assert (value(items["Tesouro"], "amount"), value(items["Caixa (Não alocado)"], "amount")) == (200, 20)


def test_atualizar_valor_entra_no_historico(client):
    item = invest(client, "300", rate="104% do CDI", liquidity="daily", maturity="2028-01-10")
    assert (item["rate"], item["liquidity"], item["maturity"]) == ("104% do CDI", "daily", "2028-01-10")
    client.patch(f"{URL}/{item['id']}", json={"current_value": "305"})
    client.patch(f"{URL}/{item['id']}", json={"current_value": "305"})
    events = client.get(f"{URL}/{item['id']}/events").json()
    assert [(e["kind"], Decimal(e["amount"]), e["date"]) for e in events] == [("valuation", 305, "2026-12-10")]
    undo_last(client, item, expected=409)


def test_resgate_conta_no_ano_em_que_aconteceu(client, add):
    add("Salário antigo", "1000", "income", "2025-05-05")
    item = invest(client, "400", date="2025-06-01")
    move(client, item, kind="withdrawal", amount="100", date="2026-02-01")
    assert Decimal(client.get("/api/v1/dashboard/wealth?year=2025").json()["projected_cash"]) == 600


def test_recusa_origem_que_nao_faz_sentido(client):
    item = invest(client, "300")
    move(client, item, expected=422, kind="withdrawal", amount="10", route="pending")
    client.post(URL, json={"name": "Reserva", "type": "Caixa", "amount": "10", "date": "2026-12-01"})
    move(client, listing(client)["Reserva"], expected=409, kind="income", amount="1", route="cash")
