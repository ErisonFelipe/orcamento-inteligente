"""
Exportação de transações em CSV (planilha) e OFX (formato dos bancos).
"""

import csv
import io
from collections import defaultdict
from datetime import date
from xml.sax.saxutils import escape

from app.models import Transaction, TransactionType

HEADER = ["Data", "Descrição", "Categoria", "Conta", "Tipo", "Valor", "Situação"]


def _signed(transaction: Transaction) -> str:
    return f"{'' if transaction.type == TransactionType.INCOME else '-'}{transaction.amount:.2f}"


def _text(value: str | None) -> str:
    """Um texto que começa como fórmula seria executado pela planilha."""
    value = value or ""
    return f"'{value}" if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def to_csv(rows: list[Transaction], today: date) -> str:
    """No formato que o Excel e o LibreOffice em português abrem direto."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
    writer.writerow(HEADER)
    for t in rows:
        kind = "Entre contas" if t.own_transfer else "Receita" if t.type == TransactionType.INCOME else "Despesa"
        writer.writerow([
            t.date.strftime("%d/%m/%Y"), _text(t.description), _text(t.category.name if t.category else None),
            _text(t.account), kind, _signed(t).replace(".", ","), "Previsto" if t.date > today else "Efetivado",
        ])
    return "\ufeff" + output.getvalue()


def to_ofx(rows: list[Transaction], today: date) -> str:
    accounts: dict[str, list[Transaction]] = defaultdict(list)
    for t in rows:
        accounts[t.account or "Sem conta"].append(t)
    parts = []
    for account, items in sorted(accounts.items()):
        entries = "".join(
            f"<STMTTRN><TRNTYPE>{'CREDIT' if t.type == TransactionType.INCOME else 'DEBIT'}</TRNTYPE>"
            f"<DTPOSTED>{t.date:%Y%m%d}</DTPOSTED><TRNAMT>{_signed(t)}</TRNAMT><FITID>{t.id}</FITID>"
            f"<MEMO>{escape(' '.join(t.description.split()))}</MEMO></STMTTRN>\n"
            for t in items
        )
        parts.append(
            "<STMTTRNRS><TRNUID>0</TRNUID><STATUS><CODE>0</CODE><SEVERITY>INFO</SEVERITY></STATUS>"
            "<STMTRS><CURDEF>BRL</CURDEF>"
            f"<BANKACCTFROM><BANKID>0</BANKID><ACCTID>{escape(account)}</ACCTID><ACCTTYPE>CHECKING</ACCTTYPE></BANKACCTFROM>\n"
            f"<BANKTRANLIST><DTSTART>{min(t.date for t in items):%Y%m%d}</DTSTART>"
            f"<DTEND>{max(t.date for t in items):%Y%m%d}</DTEND>\n{entries}</BANKTRANLIST></STMTRS></STMTTRNRS>\n"
        )
    return (
        "OFXHEADER:100\nDATA:OFXSGML\nVERSION:102\nSECURITY:NONE\nENCODING:UTF-8\nCHARSET:NONE\n"
        "COMPRESSION:NONE\nOLDFILEUID:NONE\nNEWFILEUID:NONE\n\n"
        "<OFX><SIGNONMSGSRSV1><SONRS><STATUS><CODE>0</CODE><SEVERITY>INFO</SEVERITY></STATUS>"
        f"<DTSERVER>{today:%Y%m%d}</DTSERVER><LANGUAGE>POR</LANGUAGE></SONRS></SIGNONMSGSRSV1>\n"
        f"<BANKMSGSRSV1>{''.join(parts)}</BANKMSGSRSV1></OFX>\n"
    )
