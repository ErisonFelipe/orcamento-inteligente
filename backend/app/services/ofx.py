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
MAX_AMOUNT = Decimal("9999999999.99")


class InvalidOfxError(ValueError):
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
    is_credit_card: bool
    entries: list[StatementEntry]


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
        raise InvalidOfxError(f"Valor inválido no extrato: {raw!r}.")
    if not amount.is_finite() or abs(amount) > MAX_AMOUNT:
        raise InvalidOfxError(f"Valor inválido no extrato: {raw!r}.")
    return amount.quantize(Decimal("0.01"))


def _date(raw: str) -> date:
    try:
        return date(int(raw[:4]), int(raw[4:6]), int(raw[6:8]))
    except ValueError:
        raise InvalidOfxError(f"Data inválida no extrato: {raw!r}.")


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


def parse(content: bytes) -> Statement:
    text = _decode(content)
    if "<OFX>" not in text.upper():
        raise InvalidOfxError("O arquivo não é um extrato OFX.")

    account = _field(text, "ACCTID")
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

    return Statement(is_credit_card="<CCSTMTRS>" in text.upper(), entries=entries)
