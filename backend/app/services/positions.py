"""
Movimentações dos investimentos: aporte, resgate, provento e o caixa da corretora.

Cada movimentação guarda o que mudou no investimento. Desfazer é aplicar a
mudança ao contrário. O saldo em conta é calculado a partir delas (veja
`balance_offset` em services/balance.py), então nada aqui mexe em transações.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Investment, InvestmentEvent
from app.schemas.investment import AporteCreate, EventCreate

ZERO = Decimal(0)
CENT = Decimal("0.01")
CASH_NAME = "Caixa (Não alocado)"
CASH_TYPE = "Caixa"

# De onde veio o dinheiro de um aporte novo, na tela, e a rota que fica gravada.
ORIGIN_ROUTES = {"debited": "account", "pending": "pending", "owned": "none"}


class PositionError(Exception):
    """A movimentação não é possível. A mensagem é mostrada a quem usa o app."""


def _money(value: Decimal) -> str:
    return "R$ " + f"{value:,.2f}".translate(str.maketrans(",.", ".,"))


def _round(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def is_cash(investment: Investment) -> bool:
    return investment.name == CASH_NAME or investment.type == CASH_TYPE


def value_of(investment: Investment) -> Decimal:
    return investment.amount if investment.current_value is None else investment.current_value


def _new_batch() -> str:
    return uuid4().hex


def _cash_items(db: Session) -> list[Investment]:
    items = db.scalars(select(Investment).order_by(Investment.id).with_for_update())
    return [item for item in items if is_cash(item)]


def _change(investment: Investment, event: InvestmentEvent, sign: int) -> None:
    amount = investment.amount + sign * event.cost_change
    value = value_of(investment) + sign * event.value_change
    quantity = (investment.quantity or ZERO) + sign * event.quantity_change
    pending = investment.pending_debit + sign * event.pending_change
    if min(amount, value, quantity) < 0:
        raise PositionError("Não dá para desfazer: parte deste dinheiro já foi usada. Desfaça antes o que veio depois.")

    # Sem valor atual informado, o investimento vale o que custou. Isso só muda
    # quando o valor se afasta do custo.
    if investment.current_value is not None or event.value_change != event.cost_change:
        investment.current_value = value
    investment.amount = amount
    if event.quantity_change:
        investment.quantity = quantity
    if event.pending_change:
        investment.pending_debit = pending


def _record(investment: Investment, batch: str, kind: str, route: str, day: date, amount: Decimal, **changes) -> None:
    # Sem registro de transferência, "saiu da conta" acompanharia o valor aportado.
    investment.from_account = investment.from_account
    event = InvestmentEvent(
        batch=batch, kind=kind, route=route, date=day, amount=amount,
        **{"cost_change": ZERO, "value_change": ZERO, "quantity_change": ZERO, "pending_change": ZERO, **changes},
    )
    _change(investment, event, 1)
    investment.events.append(event)


def _put(investment: Investment, batch: str, route: str, day: date, amount: Decimal,
         quantity: Decimal = ZERO, pending: Decimal = ZERO) -> None:
    _record(
        investment, batch, "contribution", route, day, amount, cost_change=amount, value_change=amount,
        quantity_change=quantity, pending_change=amount if route == "pending" else pending,
    )


def _put_in_cash(db: Session, batch: str, route: str, day: date, amount: Decimal) -> None:
    items = _cash_items(db)
    cash = next((item for item in items if value_of(item) > 0), items[0] if items else None)
    if cash is None:
        cash = Investment(name=CASH_NAME, type=CASH_TYPE, amount=ZERO, date=day, from_account=ZERO)
        db.add(cash)
    _put(cash, batch, route, day, amount)


def _take_from_cash(db: Session, batch: str, day: date, amount: Decimal) -> Decimal:
    """Tira do caixa e devolve quanto disso ainda aguarda débito na conta."""
    items = [item for item in _cash_items(db) if value_of(item) > 0]
    available = sum((value_of(item) for item in items), ZERO)
    if amount > available:
        raise PositionError(f"O caixa só tem {_money(available)}.")

    left, pending = amount, ZERO
    for item in items:
        value = value_of(item)
        taken = min(left, value)
        if taken <= 0:
            break
        item_pending = min(item.pending_debit, taken)
        _record(
            item, batch, "withdrawal", "position", day, taken,
            cost_change=-_round(item.amount * taken / value), value_change=-taken, pending_change=-item_pending,
        )
        pending += item_pending
        left -= taken
    return pending


def _withdraw(db: Session, investment: Investment, data: EventCreate, batch: str) -> None:
    if investment.pending_debit > 0:
        raise PositionError("Este investimento ainda aguarda débito na conta. Dê a baixa antes de resgatar.")
    value, held = value_of(investment), investment.quantity or ZERO
    if data.everything:
        cost, sold, quantity = investment.amount, value, held
    elif held > 0:
        if data.quantity is None:
            raise PositionError("Informe a quantidade vendida.")
        if data.quantity > held:
            raise PositionError("A quantidade vendida é maior do que a que você tem.")
        quantity = data.quantity
        cost, sold = _round(investment.amount * quantity / held), _round(value * quantity / held)
    else:
        if data.amount > value:
            raise PositionError(
                f"Este investimento vale {_money(value)}. Atualize o valor antes ou marque que resgatou tudo."
            )
        quantity, sold = ZERO, data.amount
        cost = _round(investment.amount * sold / value)
    _record(
        investment, batch, "withdrawal", data.route, data.date, data.amount,
        cost_change=-cost, value_change=-sold, quantity_change=-quantity,
    )
    if data.route == "cash":
        _put_in_cash(db, batch, "position", data.date, data.amount)


def _check_quantity(investment: Investment, quantity: Decimal | None) -> Decimal:
    if quantity is None and (investment.quantity or ZERO) > 0:
        raise PositionError("Informe a quantidade comprada, para o preço médio continuar certo.")
    return quantity or ZERO


def add_event(db: Session, investment: Investment, data: EventCreate) -> None:
    if is_cash(investment) and data.route == "cash":
        raise PositionError("Este já é o caixa.")
    batch = _new_batch()
    if data.kind == "contribution":
        quantity = _check_quantity(investment, data.quantity)
        pending = _take_from_cash(db, batch, data.date, data.amount) if data.route == "cash" else ZERO
        _put(investment, batch, data.route, data.date, data.amount, quantity, pending)
    elif data.kind == "withdrawal":
        _withdraw(db, investment, data, batch)
    else:
        grows = data.amount if data.route == "position" else ZERO
        _record(investment, batch, "income", data.route, data.date, data.amount, value_change=grows)
        if data.route == "cash":
            _put_in_cash(db, batch, "position", data.date, data.amount)
    db.commit()


def add_aporte(db: Session, data: AporteCreate) -> None:
    """
    Compra um ou mais ativos com dinheiro novo e, se ele não bastar, com o caixa.
    O que sobrar do dinheiro novo vai para o caixa.
    """
    route = ORIGIN_ROUTES[data.origin]
    allocated = sum((item.amount for item in data.items), ZERO)
    new_money = min(data.amount, allocated)
    accumulated = used = ZERO
    for item in data.items:
        # Arredondar o acumulado, e não cada parte, não perde centavos.
        accumulated += item.amount
        share = _round(new_money * accumulated / allocated) - used
        used += share
        from_cash = item.amount - share
        quantity = item.quantity or ZERO
        cash_quantity = (quantity * from_cash / item.amount).quantize(Decimal("1E-8"))
        investment = Investment(
            **item.model_dump(exclude={"amount", "quantity"}), date=data.date, amount=share,
            quantity=quantity - cash_quantity if item.quantity else None,
            from_account=share if route == "account" else ZERO,
            pending_debit=share if route == "pending" else ZERO,
        )
        db.add(investment)
        if from_cash > 0:
            batch = _new_batch()
            pending = _take_from_cash(db, batch, data.date, from_cash)
            _put(investment, batch, "cash", data.date, from_cash, cash_quantity, pending)
    if data.amount > allocated:
        _put_in_cash(db, _new_batch(), route, data.date, data.amount - allocated)
    db.commit()


def log_valuation(investment: Investment, value: Decimal, day: date) -> None:
    investment.events.append(InvestmentEvent(batch=_new_batch(), kind="valuation", route="none", date=day, amount=value))


def _undo_batch(db: Session, batch: str) -> None:
    events = db.scalars(
        select(InvestmentEvent).where(InvestmentEvent.batch == batch).order_by(InvestmentEvent.id.desc())
    ).all()
    settled = ZERO
    for event in events:
        investment = db.get(Investment, event.investment_id)
        _change(investment, event, -1)
        if investment.pending_debit < 0:
            # A baixa já foi dada: o que volta é dinheiro que saiu da conta.
            settled = -investment.pending_debit
            investment.pending_debit = ZERO
            investment.from_account = max(investment.from_account - settled, ZERO)
        elif event.pending_change < 0:
            # O outro lado, o caixa, recebe de volta já com a baixa.
            investment.pending_debit -= settled
            investment.from_account += settled
        investment.events.remove(event)
    db.flush()


def undo_event(db: Session, event: InvestmentEvent) -> None:
    if event.kind == "valuation":
        raise PositionError("Para mudar o valor atual, use Atualizar valor.")
    _undo_batch(db, event.batch)
    db.commit()


def delete(db: Session, investment: Investment) -> None:
    """Exclui o investimento. O que ele trocou com o caixa volta para onde estava."""
    linked = [e.batch for e in investment.events if e.route in ("cash", "position") and e.kind != "income"
              or e.route == "cash"]
    if is_cash(investment):
        if linked:
            raise PositionError("Este caixa já comprou ativos ou recebeu resgates. Para tirar dinheiro dele, use Resgatar.")
    else:
        for batch in reversed(linked):
            _undo_batch(db, batch)
    db.delete(investment)
    db.commit()
