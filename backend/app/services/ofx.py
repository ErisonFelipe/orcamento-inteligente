"""
Leitura de extratos OFX, de conta corrente e de cartão de crédito.

O OFX 1.x é SGML, e os bancos costumam omitir as tags de fechamento; o 2.x é
XML. Como só alguns campos interessam, os dois são lidos da mesma forma.
"""

import hashlib
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from html import unescape

from app.models.transaction import TransactionType

BLOCK = re.compile(r"<STMTTRN>(.*?)(?=</STMTTRN>|<STMTTRN>|</BANKTRANLIST>|\Z)", re.S | re.I)
INSTALLMENT = re.compile(r"[\s\-–(]*\bparc(?:ela)?\.?\s*(\d{1,2})\s*(?:/|de)\s*(\d{1,2})\)?\s*$", re.I)
STATEMENT = re.compile(r"<(CC)?STMTRS>(.*?)(?=<(?:CC)?STMTRS>|\Z)", re.S | re.I)
MAX_AMOUNT = Decimal("9999999999.99")


class InvalidStatementError(ValueError):
    pass


@dataclass(frozen=True)
class StatementEntry:
    external_id: str
    description: str
    amount: Decimal
    type: TransactionType
    date: date


@dataclass(frozen=True)
class Statement:
    """O extrato de uma conta. Um arquivo pode trazer mais de um."""

    account_id: str
    label: str
    is_credit_card: bool
    entries: list[StatementEntry]
    # Saldo informado pelo banco e a data dele, quando existem.
    balance: Decimal | None
    balance_date: date | None
    # Só para PDF: lançamentos em que não deu para saber se o dinheiro entrou
    # ou saiu, e se a soma chega ao saldo do banco (None sem saldo para comparar).
    unclear: frozenset[str] = frozenset()
    matches_balance: bool | None = True


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("cp1252", errors="replace")


def _field(text: str, tag: str) -> str:
    match = re.search(rf"<{tag}>([^<\r\n]*)", text, re.I)
    return unescape(match.group(1)).strip() if match else ""


def _amount(raw: str) -> Decimal:
    raw = raw.replace(" ", "")
    # O padrão usa ponto, mas há bancos que exportam "1.234,56".
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".") if raw.rfind(",") > raw.rfind(".") else raw.replace(",", "")
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        raise InvalidStatementError(f"Valor inválido no extrato: {raw!r}.")
    if not amount.is_finite() or abs(amount) > MAX_AMOUNT:
        raise InvalidStatementError(f"Valor inválido no extrato: {raw!r}.")
    return amount.quantize(Decimal("0.01"))


def _date(raw: str) -> date:
    try:
        return date(int(raw[:4]), int(raw[4:6]), int(raw[6:8]))
    except ValueError:
        raise InvalidStatementError(f"Data inválida no extrato: {raw!r}.")


def _description(block: str) -> str:
    name, memo = _field(block, "NAME"), _field(block, "MEMO")
    # Alguns bancos repetem o mesmo texto nos dois campos.
    if name and memo and name.lower() not in memo.lower():
        text = memo if memo.lower() in name.lower() else f"{name} - {memo}"
    else:
        text = memo or name
    text = " ".join(text.split()) or "Lançamento sem descrição"
    # "Loja - Parcela 3/10" vira "Loja (3/10)", o formato que a previsão entende.
    text, found = INSTALLMENT.subn(lambda m: f" ({int(m[1])}/{int(m[2])})", text)
    if found:
        text = text.strip()
    return text[:255]


def _balance(text: str) -> tuple[Decimal | None, date | None]:
    """O saldo é só uma ajuda: se vier ilegível, o extrato continua valendo."""
    match = re.search(r"<LEDGERBAL>(.*?)(?=</LEDGERBAL>|<AVAILBAL>|\Z)", text, re.S | re.I)
    if not match:
        return None, None
    try:
        return _amount(_field(match[1], "BALAMT")), _date(_field(match[1], "DTASOF"))
    except InvalidStatementError:
        return None, None


def _entries(text: str, account: str) -> list[StatementEntry]:
    seen: Counter[str] = Counter()
    entries = []
    for block in BLOCK.findall(text):
        signed = _amount(_field(block, "TRNAMT"))
        if signed == 0:
            continue
        day = _date(_field(block, "DTPOSTED"))
        description = _description(block)

        # Nem todo banco garante FITID único, então data, valor e descrição
        # entram na identificação, além da posição entre lançamentos idênticos.
        identity = "|".join([account, _field(block, "FITID"), day.isoformat(), str(signed), description])
        seen[identity] += 1
        external_id = hashlib.sha256(f"{identity}|{seen[identity]}".encode()).hexdigest()

        entries.append(StatementEntry(
            external_id=external_id, description=description, amount=abs(signed),
            type=TransactionType.INCOME if signed > 0 else TransactionType.EXPENSE, date=day,
        ))
    return entries


def parse(content: bytes) -> list[Statement]:
    text = _decode(content)
    if "<OFX>" not in text.upper():
        raise InvalidStatementError("O arquivo não é um extrato em OFX ou PDF.")

    bank = _field(text, "ORG")
    statements = []
    for match in STATEMENT.finditer(text):
        is_credit_card, body = bool(match[1]), match[2]
        account = _field(body, "ACCTID")
        kind = "Cartão" if is_credit_card else "Conta"
        identity = "|".join([kind, _field(body, "BANKID"), account])
        balance, balance_date = _balance(body)
        statements.append(Statement(
            account_id=hashlib.sha256(identity.encode()).hexdigest(),
            label=" ".join(filter(None, [bank[:60], kind.lower() if bank else kind, account[-4:] and f"final {account[-4:]}"])),
            is_credit_card=is_credit_card, entries=_entries(body, account),
            balance=balance, balance_date=balance_date,
        ))
    return statements
