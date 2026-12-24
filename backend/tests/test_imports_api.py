from decimal import Decimal

import pytest

from app.models import Category, Transaction
from app.services import ofx
from app.services.categorizer import categorizer

URL = "/api/v1/imports"

HEADER = "OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nENCODING:USASCII\nCHARSET:1252\n\n"


def statement(*rows, card=False, encoding="cp1252"):
    """OFX 1.x como os bancos exportam: sem fechar as tags dos campos."""
    items = "".join(
        f"<STMTTRN>\n<TRNTYPE>OTHER\n<DTPOSTED>{day}120000[-3:BRT]\n<TRNAMT>{amount}\n"
        f"<FITID>{fitid}\n<MEMO>{memo}\n</STMTTRN>\n"
        for day, amount, fitid, memo in rows
    )
    tag = "CCSTMTRS" if card else "STMTRS"
    text = f"{HEADER}<OFX>\n<{tag}>\n<ACCTID>123\n<BANKTRANLIST>\n{items}</BANKTRANLIST>\n</{tag}>\n</OFX>"
    return text.encode(encoding)


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(categorizer, "predict", lambda text: None)


def preview(client, content):
    response = client.post(
        f"{URL}/ofx/preview", content=content, headers={"Content-Type": "application/octet-stream"}
    )
    assert response.status_code == 200, response.text
    return response.json()


def confirm(client, items):
    payload = [{k: v for k, v in i.items() if k not in ("note", "selected")} for i in items]
    return client.post(URL, json={"items": payload})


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
    assert [e.description for e in ofx.parse(content).entries] == ["Açaí & Cia", "PIX - Maria"]


@pytest.mark.parametrize("raw, expected", [
    ("-1234.56", "1234.56"), ("-1234,56", "1234.56"), ("-1.234,56", "1234.56"), ("-1,234.56", "1234.56"),
])
def test_formatos_de_valor(raw, expected):
    assert ofx.parse(statement(("20261201", raw, "1", "x"))).entries[0].amount == Decimal(expected)


@pytest.mark.parametrize("raw, expected", [
    ("Loja X - Parcela 3/10", "Loja X (3/10)"),
    ("LOJA X PARC 03/10", "LOJA X (3/10)"),
    ("Loja X (Parcela 3 de 10)", "Loja X (3/10)"),
    ("Parceria 3/10", "Parceria 3/10"),
])
def test_parcela_do_cartao_vira_o_formato_do_app(raw, expected):
    assert ofx.parse(statement(("20261201", "-10", "1", raw))).entries[0].description == expected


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
    assert result["is_credit_card"] is card
    assert result["items"][0]["note"] == "card_payment"
    assert result["items"][0]["selected"] is selected


def test_categoria_vem_do_historico(client, add, db):
    add("IFOOD", "30.00", "expense", "2026-10-01", "Delivery")
    item = preview(client, statement(("20261205", "-50.00", "a", "iFood")))["items"][0]
    assert item["category_id"] == db.query(Category).one().id


def test_ignora_sugestao_de_categoria_excluida(client, add, monkeypatch):
    add("x", "1.00", "expense", "2026-10-01", "Lazer")
    monkeypatch.setattr(categorizer, "predict", lambda text: 999)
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
    response = client.post(
        f"{URL}/ofx/preview", content=content, headers={"Content-Type": "application/octet-stream"}
    )
    assert response.status_code == 400


def test_arquivo_grande_demais(client):
    response = client.post(
        f"{URL}/ofx/preview", content=b"x" * (1024 * 1024 + 1),
        headers={"Content-Type": "application/octet-stream"},
    )
    assert response.status_code == 413
