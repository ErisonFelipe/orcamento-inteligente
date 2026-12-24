"""Os PDFs são fictícios, com os desenhos mais comuns dos bancos."""

import base64
from datetime import date
from decimal import Decimal

import pytest

from app.services import pdf_statement
from app.services.categorizer import categorizer
from app.services.ofx import InvalidStatementError
from tests.pdf import make_pdf, table

TODAY = date(2026, 12, 10)


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setattr(categorizer, "predict", lambda text: None)


def read(*pages):
    return pdf_statement.parse(make_pdf(*pages), "extrato.pdf", TODAY)


def rows(statement):
    return [
        (e.date.isoformat(), e.description, ("" if e.type == "income" else "-") + str(e.amount))
        for e in statement.entries
    ]


def test_valor_com_sinal_e_saldo():
    result = read(table(
        ("Banco BBC Digital",), ("Agência 0001 Conta 123456-7",), ("Período: 01/11/2026 a 30/11/2026",),
        ("Data", "Descrição", "Valor", "Saldo"),
        ("01/11/2026", "Saldo anterior", "", "100,00"),
        ("05/11/2026", "Pix recebido Ana", "R$ 1.500,00", "R$ 1.600,00"),
        ("06/11/2026", "Mercado", "-R$ 200,50", "R$ 1.399,50"),
        ("Página 1 de 1",), columns=(40, 120, 380, 480),
    ))
    assert rows(result) == [
        ("2026-11-05", "Pix recebido Ana", "1500.00"), ("2026-11-06", "Mercado", "-200.50"),
    ]
    assert result.label == "BBC Digital final 4567"
    assert (result.balance, result.balance_date, result.matches_balance) == (Decimal("1399.50"), date(2026, 11, 6), True)


def test_colunas_de_credito_e_debito_em_duas_paginas():
    columns = (40, 100, 300, 380, 470)
    header = ("Data", "Descrição", "Crédito (R$)", "Débito (R$)", "Saldo (R$)")
    result = read(
        table(("Santander",), header, ("31/10", "SALDO ANTERIOR", "", "", "50,00"),
              ("03/11", "SALARIO", "2.000,00", "", ""), ("04/11", "ALUGUEL", "", "800,00", "1.250,00"),
              ("Emitido em 01/12/2026",), columns=columns),
        table(("07/11", "FARMACIA", "", "50,00", "1.200,00"), columns=columns),
    )
    assert rows(result) == [
        ("2026-11-03", "SALARIO", "2000.00"), ("2026-11-04", "ALUGUEL", "-800.00"), ("2026-11-07", "FARMACIA", "-50.00"),
    ]
    assert result.matches_balance is True


def test_secoes_de_entradas_e_saidas_com_descricao_em_varias_linhas():
    result = read(table(
        ("Nubank",), ("01 DE NOVEMBRO DE 2026 a 30 DE NOVEMBRO DE 2026",),
        ("Saldo inicial", "", "10,00"), ("Saldo final do período", "", "250,00"),
        ("05 NOV 2026", "Total de entradas", "+ 300,00"),
        ("", "Transferência recebida pelo Pix", "300,00"), ("", "Fulano - Banco X", ""),
        ("", "Total de saídas", "- 40,00"), ("", "Compra no débito Padaria", "40,00"),
        ("07 NOV 2026", "Total de saídas", "- 20,00"), ("", "Uber", "20,00"), columns=(40, 130, 480),
    ))
    assert rows(result) == [
        ("2026-11-05", "Transferência recebida pelo Pix Fulano - Banco X", "300.00"),
        ("2026-11-05", "Compra no débito Padaria", "-40.00"), ("2026-11-07", "Uber", "-20.00"),
    ]
    assert result.matches_balance is True


def test_sinal_descoberto_pelo_saldo_do_mais_novo_para_o_mais_antigo():
    result = read(table(
        ("20/11/2026 10:15", "Loja", "30,00", "70,00"), ("19/11/2026 09:00", "Ana", "60,00", "100,00"),
        ("18/11/2026 08:00", "Pix enviado", "10,00", "40,00"), columns=(40, 150, 380, 480),
    ))
    assert rows(result) == [
        ("2026-11-20", "Loja", "-30.00"), ("2026-11-19", "Ana", "60.00"), ("2026-11-18", "Pix enviado", "-10.00"),
    ]
    assert result.balance == 70 and result.matches_balance is True


def test_letras_c_e_d_e_ano_ausente():
    result = read(table(
        ("Emitido em 05/01/2026",), ("28/12", "Venda", "100,00 C"), ("02/01", "Tarifa", "9,90 D"),
        columns=(40, 120, 400),
    ))
    assert rows(result) == [("2025-12-28", "Venda", "100.00"), ("2026-01-02", "Tarifa", "-9.90")]
    assert result.matches_balance is None and result.balance is None


def test_soma_errada_e_denunciada():
    result = read(table(
        ("Saldo anterior", "", "100,00"), ("05/11/2026", "Mercado", "-20,00"), ("Saldo final", "", "50,00"),
        columns=(40, 160, 400),
    ))
    assert result.matches_balance is False


def test_rendimento_do_saldo_e_lancamento():
    result = read(table(("05/11/2026", "Rendimento do saldo", "1,23"), columns=(40, 120, 400)))
    assert rows(result) == [("2026-11-05", "Rendimento do saldo", "1.23")]


@pytest.mark.parametrize("page, message", [
    ([(40, 60, "Contrato qualquer")], "não reconheceu"), ([], "imagem"),
    ([(40, 60, "Fatura"), (40, 80, "Pagamento mínimo 10,00")], "fatura"),
])
def test_pdf_que_nao_serve(page, message):
    with pytest.raises(InvalidStatementError, match=message):
        read(page)


def test_pdf_danificado():
    with pytest.raises(InvalidStatementError, match="danificado"):
        pdf_statement.parse(b"%PDF-1.4 lixo", "x.pdf", TODAY)


def test_modelo_nao_mostra_dados():
    layout = pdf_statement.anonymous_layout(make_pdf([
        (40, 60, "05/11/2026 Pix recebido de João Silva"), (400, 60, "R$ 1.234,56"), (40, 80, "CPF 123.456.789-00 joao@x.com"),
    ]))
    assert "Pix recebido de Aaaa Aaaaa" in layout and "R$ 9.999,99" in layout and "99/99/9999" in layout
    assert not any(secret in layout for secret in ("João", "Silva", "joao", "1.234", "123", "CPF"))


def test_importa_pdf_pela_api(client):
    content = make_pdf(table(
        ("Banco BBC",), ("Saldo anterior", "", "100,00"), ("05/11/2026", "Pix enviado", "-30,00"),
        ("06/11/2026", "Fulano de Tal", "8,00"), columns=(40, 160, 400),
    ))
    file = {"name": "bbc.pdf", "content": base64.b64encode(content).decode()}
    result = client.post("/api/v1/imports/preview", json={"files": [file]}).json()
    assert {i["description"]: (i["note"], i["selected"]) for i in result["items"]} == {
        "Pix enviado": (None, True), "Fulano de Tal": ("unclear_sign", False),
    }
    assert result["accounts"][0]["matches_balance"] is None
    layout = client.post("/api/v1/imports/pdf-layout", json=file)
    assert layout.status_code == 200 and "Aaaaaa de Aaa" in layout.json()["layout"]
