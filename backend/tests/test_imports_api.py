import base64
from decimal import Decimal

import pytest

from app.models import AccountOpening, Category, Transaction
from app.services import ofx
from app.services import statement_import

URL = "/api/v1/imports"

HEADER = "OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nENCODING:USASCII\nCHARSET:1252\n\n"


def statement(*rows, card=False, encoding="cp1252", account="123", balance=None):
    """OFX 1.x como os bancos exportam: sem fechar as tags dos campos."""
    items = "".join(
        f"<STMTTRN>\n<TRNTYPE>OTHER\n<DTPOSTED>{day}120000[-3:BRT]\n<TRNAMT>{amount}\n"
        f"<FITID>{fitid}\n<MEMO>{memo}\n</STMTTRN>\n"
        for day, amount, fitid, memo in rows
    )
    ledger = f"<LEDGERBAL>\n<BALAMT>{balance[0]}\n<DTASOF>{balance[1]}\n</LEDGERBAL>\n" if balance else ""
    tag = "CCSTMTRS" if card else "STMTRS"
    text = f"{HEADER}<OFX>\n<{tag}>\n<ACCTID>{account}\n<BANKTRANLIST>\n{items}</BANKTRANLIST>\n{ledger}</{tag}>\n</OFX>"
    return text.encode(encoding)


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(statement_import, "category_predictor", lambda db: lambda text: None)


def send(client, *contents):
    files = [
        {"name": f"extrato{i}.ofx", "content": base64.b64encode(content).decode()}
        for i, content in enumerate(contents, 1)
    ]
    return client.post(f"{URL}/preview", json={"files": files})


def preview(client, *contents):
    response = send(client, *contents)
    assert response.status_code == 200, response.text
    return response.json()


def confirm(client, items, openings=()):
    payload = [{k: v for k, v in i.items() if k not in ("note", "selected")} for i in items]
    return client.post(URL, json={"items": payload, "openings": list(openings)})


def test_le_conta_corrente_com_acentos(client, db):
    result = preview(client, statement(
        ("20261205", "5000.00", "a1", "Salário"), ("20261206", "-42.90", "a2", "Padaria São João"),
    ))
    assert [(i["description"], i["amount"], i["type"], i["date"]) for i in result["items"]] == [
        ("Padaria São João", "42.90", "expense", "2026-12-06"),
        ("Salário", "5000.00", "income", "2026-12-05"),
    ]
    assert all(i["selected"] and i["note"] is None for i in result["items"])
    assert db.query(Transaction).count() == 0  # a prévia não grava


def test_le_ofx_em_xml():
    content = (
        '<?xml version="1.0" encoding="UTF-8"?><OFX><STMTRS><BANKTRANLIST>'
        "<STMTTRN><DTPOSTED>20261201</DTPOSTED><TRNAMT>-10.00</TRNAMT><FITID>1</FITID>"
        "<NAME>Açaí &amp; Cia</NAME><MEMO>Açaí &amp; Cia</MEMO></STMTTRN>"
        "<STMTTRN><DTPOSTED>20261202</DTPOSTED><TRNAMT>-20.00</TRNAMT><FITID>2</FITID>"
        "<NAME>PIX</NAME><MEMO>Maria</MEMO></STMTTRN></BANKTRANLIST></STMTRS></OFX>"
    ).encode()
    assert [e.description for e in ofx.parse(content)[0].entries] == ["Açaí & Cia", "PIX - Maria"]


@pytest.mark.parametrize("raw, expected", [
    ("-1234.56", "1234.56"), ("-1234,56", "1234.56"), ("-1.234,56", "1234.56"), ("-1,234.56", "1234.56"),
])
def test_formatos_de_valor(raw, expected):
    assert ofx.parse(statement(("20261201", raw, "1", "x")))[0].entries[0].amount == Decimal(expected)


@pytest.mark.parametrize("raw, expected", [
    ("Loja X - Parcela 3/10", "Loja X (3/10)"),
    ("LOJA X PARC 03/10", "LOJA X (3/10)"),
    ("Loja X (Parcela 3 de 10)", "Loja X (3/10)"),
    ("Parceria 3/10", "Parceria 3/10"),
])
def test_parcela_do_cartao_vira_o_formato_do_app(raw, expected):
    assert ofx.parse(statement(("20261201", "-10", "1", raw)))[0].entries[0].description == expected


def test_importar_o_mesmo_extrato_duas_vezes_nao_duplica(client, db):
    content = statement(("20261205", "-10.00", "a1", "Café"), ("20261206", "-20.00", "a2", "Almoço"))
    items = preview(client, content)["items"]
    assert confirm(client, items).json() == {"created": 2, "skipped": 0}

    again = preview(client, content)["items"]
    assert [(i["note"], i["selected"]) for i in again] == [("already_imported", False)] * 2
    assert confirm(client, items).json() == {"created": 0, "skipped": 2}
    assert db.query(Transaction).count() == 2


def test_lancamentos_identicos_no_mesmo_dia_sao_mantidos(client):
    items = preview(client, statement(*[("20261205", "-5.00", "0", "Ônibus")] * 2))["items"]
    assert confirm(client, items).json()["created"] == 2


def test_transacao_excluida_pode_ser_importada_de_novo(client, db):
    content = statement(("20261205", "-10.00", "a1", "Café"))
    confirm(client, preview(client, content)["items"])
    client.delete(f"/api/v1/transactions/{db.query(Transaction).one().id}")
    assert preview(client, content)["items"][0]["note"] is None


def test_avisa_sobre_o_que_ja_foi_digitado(client, add):
    add("almoço", "20.00", "expense", "2026-12-04")
    result = preview(client, statement(
        ("20261205", "-20.00", "a1", "RESTAURANTE LTDA"), ("20261206", "-20.00", "a2", "OUTRO LTDA"),
    ))["items"]
    by_name = {i["description"]: i for i in result}
    # Uma transação digitada explica só um dos dois lançamentos.
    assert sorted(str(i["note"]) for i in result) == ["None", "possible_duplicate"]
    assert not next(i for i in by_name.values() if i["note"])["selected"]


@pytest.mark.parametrize("card, selected", [(True, False), (False, True)])
def test_pagamento_de_fatura(client, card, selected):
    row = ("20261205", "900.00", "a", "Pagamento recebido") if card else (
        "20261205", "-900.00", "a", "Pagamento de fatura")
    result = preview(client, statement(row, card=card))
    assert result["accounts"][0]["is_credit_card"] is card
    assert result["items"][0]["note"] == "card_payment"
    assert result["items"][0]["selected"] is selected


def test_categoria_vem_do_historico(client, add, db):
    add("IFOOD", "30.00", "expense", "2026-10-01", "Delivery")
    item = preview(client, statement(("20261205", "-50.00", "a", "iFood")))["items"][0]
    assert item["category_id"] == db.query(Category).one().id


def test_ignora_sugestao_de_categoria_excluida(client, add, monkeypatch):
    add("x", "1.00", "expense", "2026-10-01", "Lazer")
    monkeypatch.setattr(statement_import, "category_predictor", lambda db: lambda text: 999)
    assert preview(client, statement(("20261205", "-50.00", "a", "Bar")))["items"][0]["category_id"] is None


def test_categoria_invalida_nao_grava_nada(client, db):
    items = preview(client, statement(("20261205", "-1.00", "a", "A"), ("20261205", "-2.00", "b", "B")))["items"]
    items[0]["category_id"] = 999
    assert confirm(client, items).status_code == 409
    assert db.query(Transaction).count() == 0


@pytest.mark.parametrize("content", [
    b"data;valor\n01/12/2026;10", b"\xff\xfe\x00",
    statement(("2026", "-1.00", "a", "A")), statement(("20261205", "abc", "a", "A")),
    statement(("20261205", "NaN", "a", "A")),
])
def test_arquivo_invalido(client, content):
    response = send(client, content)
    assert response.status_code == 400


def test_arquivo_grande_demais(client):
    response = send(client, b"x" * (5 * 1024 * 1024 + 1))
    assert response.status_code == 413


# --- Vários extratos, saldo inicial e transferências ---

SALARY = ("20260905", "5000.00", "a1", "Salário")
RENT = ("20260910", "-1500.00", "a2", "Aluguel")


def cash(client):
    return Decimal(client.get("/api/v1/dashboard/cashflow").json()["current_balance"])


def openings(result):
    return [
        {"account_id": a["id"], "label": a["label"], "amount": a["opening"]["amount"], "date": a["opening"]["date"]}
        for a in result["accounts"] if a["opening"] and a["opening"]["selected"]
    ]


def selected(result):
    return [i for i in result["items"] if i["selected"]]


def notes(result):
    return {i["description"]: i["note"] for i in result["items"]}


def test_saldo_inicial_vem_do_extrato_e_nao_vira_receita(client):
    result = preview(client, statement(SALARY, RENT, balance=("4300.00", "20261201")))
    opening = result["accounts"][0]["opening"]
    assert opening == {"amount": "800.00", "date": "2026-09-04", "selected": True}
    assert confirm(client, selected(result), openings(result)).status_code == 201
    assert cash(client) == 4300
    assert Decimal(client.get("/api/v1/balance").json()["monthly_income"]) == Decimal("1666.67")
    # Não oferece de novo, e pode ser desfeito.
    again = preview(client, statement(SALARY, balance=("1.00", "20261201")))
    assert again["accounts"][0]["opening"] is None
    listed = client.get(f"{URL}/openings").json()
    assert [o["amount"] for o in listed] == ["800.00"]
    assert client.delete(f"{URL}/openings/{listed[0]['account_id']}").status_code == 204
    assert cash(client) == 3500


def test_extratos_mensais_da_mesma_conta_se_juntam(client):
    result = preview(
        client, statement(SALARY, RENT, balance=("4300", "20260930")),
        statement(RENT, ("20261001", "-300.00", "a3", "Mercado"), balance=("4000", "20261031")),
    )
    assert len(result["accounts"]) == 1 and len(result["items"]) == 3
    confirm(client, selected(result), openings(result))
    assert cash(client) == 4000


def test_extrato_mais_antigo_importado_depois_nao_muda_o_saldo(client, db):
    result = preview(client, statement(RENT, balance=("4300", "20261201")))
    confirm(client, selected(result), openings(result))
    older = preview(client, statement(SALARY))
    confirm(client, selected(older))
    assert cash(client) == 4300
    assert db.query(AccountOpening).one().amount == 800


def test_saldo_inicial_desmarcado_se_ja_ha_transacoes_antigas(client, add):
    add("Saldo inicial", "800", "income", "2026-08-01")
    opening = preview(client, statement(SALARY, balance=("5800", "20261201")))["accounts"][0]["opening"]
    assert opening["amount"] == "800.00" and not opening["selected"]


@pytest.mark.parametrize("balance", [None, ("", "20261201"), ("10", "00000000")])
def test_extrato_sem_saldo_legivel(client, balance):
    result = preview(client, statement(SALARY, balance=balance))
    assert result["accounts"][0]["opening"] == {"amount": None, "date": "2026-09-04", "selected": False}


def test_transferencia_entre_contas_proprias(client):
    result = preview(
        client,
        statement(("20261201", "-700", "1", "PIX para mim"), ("20261201", "-50", "2", "Mercado"),
                  ("20261205", "-900", "3", "Pagamento de fatura"), balance=("350", "20261206")),
        statement(("20261202", "700", "1", "PIX recebido"), ("20261220", "50", "2", "PIX da Ana"),
                  account="456", balance=("750", "20261220")),
        statement(("20261205", "900", "1", "Pagamento recebido"), ("20261203", "-80", "2", "Loja"), card=True),
    )
    assert notes(result) == {
        "PIX para mim": "own_transfer", "PIX recebido": "own_transfer", "Mercado": None, "PIX da Ana": None,
        "Pagamento de fatura": "own_transfer", "Pagamento recebido": "own_transfer", "Loja": None,
    }
    assert {i["description"] for i in selected(result)} == {"Mercado", "PIX da Ana", "Loja"}


def test_valores_iguais_na_mesma_conta_nao_sao_transferencia(client):
    result = preview(client, statement(("20261201", "-70", "1", "A"), ("20261201", "70", "2", "B")))
    assert notes(result) == {"A": None, "B": None}


@pytest.mark.parametrize("description, note", [
    ("APLICACAO RDB", "investment"), ("Resgate CDB", "investment"), ("Dinheiro guardado na Caixinha", "investment"),
    ("Rendimento da aplicação", None), ("Aplicativo de táxi", None),
])
def test_aplicacao_nao_e_gasto(client, description, note):
    assert notes(preview(client, statement(("20261201", "-70", "1", description)))) == {description: note}


def test_arquivo_com_duas_contas():
    one, two = (statement(("20261201", "-1", "1", n), account=n).decode() for n in ("1111", "2222"))
    body = two[two.index("<STMTRS>"):]
    parsed = ofx.parse((one.replace("</OFX>", "") + body).encode())
    assert [(s.label, [e.description for e in s.entries]) for s in parsed] == [
        ("Conta final 1111", ["1111"]), ("Conta final 2222", ["2222"]),
    ]


def test_erro_diz_qual_arquivo(client):
    response = send(client, statement(SALARY), b"%PDF-1.4")
    assert response.status_code == 400 and response.json()["detail"].startswith("extrato2.ofx")


def test_parcela_de_divida_ja_lancada_vem_desmarcada(client):
    client.post("/api/v1/balance/items", json={
        "kind": "liability", "name": "Empréstimo", "value": "200", "monthly_flow": "-100", "next_due": "2026-12-20",
    })
    # Paga 5 dias antes do vencimento, com o nome que o banco dá.
    result = preview(client, statement(("20261215", "-100.00", "a1", "DEB AUT BANCO X")))["items"]
    assert [(i["note"], i["selected"]) for i in result] == [("possible_duplicate", False)]
