"""
Importação de extrato em duas etapas: prévia (não grava) e confirmação.
"""

import re
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, ImportedTransaction, Transaction, TransactionType
from app.schemas.statement import ImportRequest, ImportResult, StatementItem, StatementPreview
from app.services.categorizer import categorizer
from app.services.ofx import Statement

# Diferença aceita entre a data digitada e a data em que o banco registrou.
DUPLICATE_WINDOW = timedelta(days=3)
CARD_PAYMENT = re.compile(r"\b(pagamento|pagto|pgto)\b.*\b(fatura|cart[aã]o|recebido|efetuado)\b", re.I)


def _existing_ids(db: Session, external_ids: list[str]) -> set[str]:
    return set(db.scalars(
        select(ImportedTransaction.external_id).where(ImportedTransaction.external_id.in_(external_ids))
    ))


def _manual_transactions(db: Session, statement: Statement) -> list[Transaction]:
    days = [e.date for e in statement.entries]
    return list(db.scalars(
        select(Transaction)
        .outerjoin(ImportedTransaction, ImportedTransaction.transaction_id == Transaction.id)
        .where(ImportedTransaction.external_id.is_(None))
        .where(Transaction.date.between(min(days) - DUPLICATE_WINDOW, max(days) + DUPLICATE_WINDOW))
    ))


def _category_finder(db: Session):
    """Categoria já usada para a mesma descrição; se não houver, a sugestão da IA."""
    history = {
        (row.type, row.description.lower()): row.category_id
        for row in db.execute(
            select(Transaction.type, Transaction.description, Transaction.category_id)
            .where(Transaction.category_id.isnot(None))
            .order_by(Transaction.date, Transaction.id)
        )
    }
    valid_ids = set(db.scalars(select(Category.id)))

    def find(type_: TransactionType, description: str) -> int | None:
        known = history.get((type_, description.lower()))
        if known is not None:
            return known
        # O modelo salvo pode citar uma categoria que já foi excluída.
        predicted = categorizer.predict(description) if valid_ids else None
        return predicted if predicted in valid_ids else None

    return find


def preview(db: Session, statement: Statement) -> StatementPreview:
    if not statement.entries:
        return StatementPreview(is_credit_card=statement.is_credit_card, items=[])

    imported = _existing_ids(db, [e.external_id for e in statement.entries])
    manual = _manual_transactions(db, statement)
    find_category = _category_finder(db)

    items = []
    for entry in sorted(statement.entries, key=lambda e: e.date, reverse=True):
        note = None
        if entry.external_id in imported:
            note = "already_imported"
        else:
            candidates = [
                t for t in manual
                if t.type == entry.type and t.amount == entry.amount
                and abs(t.date - entry.date) <= DUPLICATE_WINDOW
            ]
            if candidates:
                # Cada transação digitada só justifica um lançamento do extrato.
                manual.remove(min(candidates, key=lambda t: abs(t.date - entry.date)))
                note = "possible_duplicate"
            elif CARD_PAYMENT.search(entry.description):
                note = "card_payment"

        # No extrato da conta, o pagamento da fatura é o único registro desses
        # gastos para quem não importa o cartão. No do cartão, nunca é receita.
        selected = note is None or (note == "card_payment" and not statement.is_credit_card)
        items.append(StatementItem(
            external_id=entry.external_id, description=entry.description, amount=entry.amount,
            type=entry.type, date=entry.date, note=note, selected=selected,
            category_id=find_category(entry.type, entry.description),
        ))

    return StatementPreview(is_credit_card=statement.is_credit_card, items=items)


def confirm(db: Session, request: ImportRequest) -> ImportResult:
    """Grava tudo ou nada. Lançamentos já importados são ignorados."""
    unique = {item.external_id: item for item in request.items}
    existing = _existing_ids(db, list(unique))
    new = [item for external_id, item in unique.items() if external_id not in existing]

    pairs = [(item.external_id, Transaction(**item.model_dump(exclude={"external_id"}))) for item in new]
    db.add_all(transaction for _, transaction in pairs)
    db.flush()
    db.add_all(
        ImportedTransaction(external_id=external_id, transaction_id=transaction.id)
        for external_id, transaction in pairs
    )
    db.commit()
    return ImportResult(created=len(new), skipped=len(request.items) - len(new))
