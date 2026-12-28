"""
Importação de extrato em duas etapas: prévia (não grava) e confirmação.
"""

import re
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import AccountOpening, Category, ImportedTransaction, Transaction, TransactionType
from app.schemas.statement import (
    ImportRequest, ImportResult, OpeningSuggestion, StatementAccount, StatementItem, StatementPreview,
)
from app.services.categorizer import category_predictor
from app.services.description import split
from app.services.ofx import Statement, StatementEntry

# Diferença aceita entre duas datas do mesmo fato: a digitada e a do banco, ou
# a saída de uma conta e a entrada em outra.
DATE_WINDOW = timedelta(days=3)
# A parcela de uma dívida já está lançada na data de vencimento, mas pode ser
# paga antes ou depois. Como é mensal, a janela maior não alcança a seguinte.
DEBT_WINDOW = timedelta(days=10)
CARD_PAYMENT = re.compile(r"\b(pagamento|pagto|pgto)\b.*\b(fatura|cart[aã]o|recebido|efetuado)\b", re.I)
# Rendimento é receita de verdade, então não entra aqui.
INVESTMENT = re.compile(
    r"^(?!.*rendimento).*\b(aplic|aplica[cç][aã]o|resgate|caixinha|cofrinho|[cr]db|tesouro direto)\b", re.I
)


def _existing_ids(db: Session, external_ids: list[str]) -> set[str]:
    return set(db.scalars(
        select(ImportedTransaction.external_id).where(ImportedTransaction.external_id.in_(external_ids))
    ))


def _manual_transactions(db: Session, entries: list[StatementEntry]) -> list[Transaction]:
    days = [e.date for e in entries]
    return list(db.scalars(
        select(Transaction)
        .outerjoin(ImportedTransaction, ImportedTransaction.transaction_id == Transaction.id)
        .where(ImportedTransaction.external_id.is_(None))
        .where(Transaction.date.between(min(days) - DEBT_WINDOW, max(days) + DEBT_WINDOW))
    ))


def _category_finder(db: Session):
    """Categoria já usada para o mesmo título; se não houver, a sugestão da IA."""
    history = {
        (row.type, split(row.description)[0].lower()): row.category_id
        for row in db.execute(
            select(Transaction.type, Transaction.description, Transaction.category_id)
            .where(Transaction.category_id.isnot(None))
            .order_by(Transaction.date, Transaction.id)
        )
    }
    valid_ids = set(db.scalars(select(Category.id)))
    predict = category_predictor(db)

    def find(type_: TransactionType, description: str) -> int | None:
        known = history.get((type_, split(description)[0].lower()))
        if known is not None:
            return known
        predicted = predict(description)
        return predicted if predicted in valid_ids else None

    return find


def _merge_by_account(statements: list[Statement]) -> list[Statement]:
    """Junta os extratos da mesma conta (um por mês, por exemplo), sem repetir lançamentos."""
    grouped: dict[str, list[Statement]] = defaultdict(list)
    for statement in statements:
        grouped[statement.account_id].append(statement)

    merged = []
    for parts in grouped.values():
        # Vale o saldo mais recente.
        latest = max(parts, key=lambda s: s.balance_date or date.min)
        entries = {e.external_id: e for part in parts for e in part.entries}
        merged.append(Statement(
            account_id=latest.account_id, label=latest.label, is_credit_card=latest.is_credit_card,
            entries=list(entries.values()), balance=latest.balance, balance_date=latest.balance_date,
            unclear=frozenset().union(*(p.unclear for p in parts)),
            matches_balance=_all_match(parts),
        ))
    return merged


def _all_match(parts: list[Statement]) -> bool | None:
    results = {p.matches_balance for p in parts}
    return False if False in results else None if None in results else True


def _signed_total(entries: Iterable) -> Decimal:
    return sum((e.amount if e.type == TransactionType.INCOME else -e.amount for e in entries), Decimal(0))


def _suggest_opening(db: Session, statement: Statement) -> OpeningSuggestion | None:
    """Saldo antes do primeiro lançamento: o do banco, desfazendo o que está no extrato."""
    if statement.is_credit_card or db.scalar(
        select(AccountOpening).where(AccountOpening.account_id == statement.account_id)
    ):
        return None
    if statement.entries:
        day = min(e.date for e in statement.entries) - timedelta(days=1)
    elif statement.balance_date:
        day = statement.balance_date
    else:
        return None

    amount = None
    if statement.balance is not None:
        amount = statement.balance - _signed_total(
            e for e in statement.entries if e.date <= statement.balance_date
        )
    # Sem nenhum saldo inicial gravado, transações mais antigas indicam que ele
    # pode ter sido lançado à mão. Nesse caso, a pessoa decide.
    has_older = not db.scalar(select(exists().where(AccountOpening.account_id.isnot(None)))) and db.scalar(
        select(exists().where(Transaction.date <= day))
    )
    selected = amount is not None and not has_older and statement.matches_balance is not False
    return OpeningSuggestion(amount=amount, date=day, selected=selected)


def _own_transfers(statements: list[Statement], ignored: set[str]) -> set[str]:
    """Pares de mesmo valor que saem de uma conta e entram em outra em data próxima."""
    movements = [(s.account_id, e) for s in statements for e in s.entries if e.external_id not in ignored]
    incoming: dict[Decimal, list[tuple[str, StatementEntry]]] = defaultdict(list)
    for account, entry in movements:
        if entry.type == TransactionType.INCOME:
            incoming[entry.amount].append((account, entry))

    found = set()
    for account, out in sorted(movements, key=lambda m: m[1].date):
        if out.type != TransactionType.EXPENSE:
            continue
        candidates = [
            c for c in incoming[out.amount]
            if c[0] != account and abs(c[1].date - out.date) <= DATE_WINDOW
        ]
        if candidates:
            match = min(candidates, key=lambda c: abs(c[1].date - out.date))
            incoming[out.amount].remove(match)
            found |= {out.external_id, match[1].external_id}
    return found


def preview(db: Session, statements: list[Statement]) -> StatementPreview:
    statements = _merge_by_account(statements)
    accounts = [
        StatementAccount(
            id=s.account_id, label=s.label, is_credit_card=s.is_credit_card,
            matches_balance=s.matches_balance, opening=_suggest_opening(db, s),
        ) for s in statements
    ]
    entries = [e for s in statements for e in s.entries]
    if not entries:
        return StatementPreview(accounts=accounts, items=[])

    notes: dict[str, str] = dict.fromkeys(_existing_ids(db, [e.external_id for e in entries]), "already_imported")
    manual = _manual_transactions(db, entries)
    for entry in sorted(entries, key=lambda e: e.date, reverse=True):
        candidates = [
            t for t in manual
            if t.type == entry.type and t.amount == entry.amount
            and abs(t.date - entry.date) <= (DEBT_WINDOW if t.balance_item_id else DATE_WINDOW)
        ]
        if entry.external_id not in notes and candidates:
            # Cada transação digitada só justifica um lançamento do extrato.
            manual.remove(min(candidates, key=lambda t: abs(t.date - entry.date)))
            notes[entry.external_id] = "possible_duplicate"
    for statement in statements:
        for external_id in statement.unclear:
            notes.setdefault(external_id, "unclear_sign")
    notes |= dict.fromkeys(_own_transfers(statements, set(notes)), "own_transfer")

    find_category = _category_finder(db)
    items = []
    for statement in statements:
        for entry in statement.entries:
            note = notes.get(entry.external_id)
            if note is None and CARD_PAYMENT.search(entry.description):
                note = "card_payment"
            elif note is None and not statement.is_credit_card and INVESTMENT.search(entry.description):
                note = "investment"
            # No extrato da conta, o pagamento da fatura é o único registro desses
            # gastos para quem não importa o cartão. No do cartão, nunca é receita.
            selected = note is None or (note == "card_payment" and not statement.is_credit_card)
            items.append(StatementItem(
                external_id=entry.external_id, account_id=statement.account_id,
                description=entry.description, amount=entry.amount, type=entry.type, date=entry.date,
                note=note, selected=selected, category_id=find_category(entry.type, entry.description),
            ))
    items.sort(key=lambda i: i.date, reverse=True)
    return StatementPreview(accounts=accounts, items=items)


def confirm(db: Session, request: ImportRequest) -> ImportResult:
    """Grava tudo ou nada. Lançamentos já importados são ignorados."""
    unique = {item.external_id: item for item in request.items}
    existing = _existing_ids(db, list(unique))
    new = [item for external_id, item in unique.items() if external_id not in existing]

    pairs = [
        (item.external_id, Transaction(**item.model_dump(exclude={"external_id", "account_id"})))
        for item in new
    ]
    db.add_all(transaction for _, transaction in pairs)
    db.flush()
    db.add_all(
        ImportedTransaction(external_id=external_id, transaction_id=transaction.id)
        for external_id, transaction in pairs
    )

    # Um extrato mais antigo que o saldo inicial já está dentro dele: o saldo
    # inicial recua até o começo desse extrato.
    openings = {o.account_id: o for o in db.scalars(select(AccountOpening))}
    for account_id, opening in openings.items():
        older = [i for i in new if i.account_id == account_id and i.date <= opening.date]
        if older:
            opening.amount -= _signed_total(older)
            opening.date = min(i.date for i in older) - timedelta(days=1)
    db.add_all(
        AccountOpening(**opening.model_dump())
        for opening in request.openings if opening.account_id not in openings
    )
    db.commit()
    return ImportResult(created=len(new), skipped=len(request.items) - len(new))
