"""
Endpoints para o Dashboard (dados agregados, previsão e patrimônio).
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, case
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.schemas.dashboard import (
    CategoryExpense, 
    DashboardSummary, 
    MonthlySummary, 
    MonthTotals,
    ForecastInfo,
    AnnualWealthSummary, 
    InsightsResponse, 
    InsightItem, 
    IncomeSimulationRequest, 
    IncomeSimulationResponse, 
    ProjectionResponse, 
    CashflowForecast, 
    CashflowMonth,
    ProjectionMonth, 
    RecurringExpensesResponse, 
    RecurringExpense,
    ExpenseIncreasesResponse,
    ExpenseIncrease,
)
from app.services.balance import balance_offset, total_invested
from app.services.projection import PARTIAL_MONTH_DAY, Entry, Projection, project, rest_of_month, totals

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def get_today() -> date:
    """Data de hoje como dependência, para os testes poderem fixá-la."""
    return date.today()


Today = Annotated[date, Depends(get_today)]


def load_entries(db: Session) -> list[Entry]:
    stmt = select(
        Transaction.description, Transaction.amount, Transaction.type, Transaction.date, Transaction.balance_item_id
    ).where(~Transaction.own_transfer)
    return [
        Entry(
            description=row.description, amount=row.amount, type=row.type, date=row.date,
            balance_item_id=row.balance_item_id,
        )
        for row in db.execute(stmt)
    ]


def comparison_periods(month: int, year: int, today: date) -> tuple[date, date, date, date, str]:
    """
    Período do mês pedido e o equivalente no mês anterior.

    No mês em andamento, compara só até o dia de hoje nos dois meses. Sem isso,
    todo começo de mês parece uma grande economia.
    """
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    last_day_prev = first_day - timedelta(days=1)
    first_day_prev = last_day_prev.replace(day=1)
    label = "mês passado"

    if first_day <= today < last_day:
        last_day = today
        last_day_prev = last_day_prev.replace(day=min(today.day, last_day_prev.day))
        label = "mesmo período do mês passado"

    return first_day, last_day, first_day_prev, last_day_prev, label


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
    month: int | None = Query(None, ge=1, le=12),
    year: int | None = Query(None),
):
    target_month = month if month is not None else today.month
    target_year = year if year is not None else today.year
    
    first_day = date(target_year, target_month, 1)
    last_day = date(target_year, target_month, calendar.monthrange(target_year, target_month)[1])

    stmt_cat = (
        select(
            Category.id.label("category_id"),
            func.coalesce(Category.name, "Sem categoria").label("name"),
            func.coalesce(Category.color, "#94a3b8").label("color"),
            func.sum(Transaction.amount).label("total"),
        )
        .select_from(Transaction)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
        .where(Transaction.date >= first_day)
        .where(Transaction.date <= last_day)
        .group_by(Category.id, Category.name, Category.color)
        .order_by(func.sum(Transaction.amount).desc())
    )
    expenses_result = db.execute(stmt_cat).all()
    expenses_by_category = [
        CategoryExpense(
            category_id=row.category_id, name=row.name, color=row.color, total=row.total
        ) for row in expenses_result
    ]

    stmt_monthly = (
        select(
            func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"),
            func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
        )
        .where(~Transaction.own_transfer)
        .where(Transaction.date >= first_day)
        .where(Transaction.date <= last_day)
    )
    res_monthly = db.execute(stmt_monthly).first()
    month_income = Decimal(res_monthly.income or 0)
    month_expense = Decimal(res_monthly.expense or 0)

    month_col = func.to_char(Transaction.date, 'YYYY-MM').label('month')
    stmt_history = (
        select(
            month_col,
            func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"),
            func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
        )
        .where(~Transaction.own_transfer)
        .group_by(month_col).order_by(month_col.asc())
    )
    history_result = db.execute(stmt_history).all()
    monthly_summary = [MonthlySummary(month=row.month, income=row.income, expense=row.expense) for row in history_result]

    entries = load_entries(db)
    done = totals(entries, first_day, min(last_day, today))
    left = totals(entries, max(first_day, today + timedelta(days=1)), last_day)
    previous = None
    if first_day <= today:
        _, _, previous_start, previous_end, _ = comparison_periods(target_month, target_year, today)
        oldest = min((e.date for e in entries), default=today)
        # Um extrato que começa no meio do mês faria a comparação parecer um salto.
        if oldest <= previous_start.replace(day=PARTIAL_MONTH_DAY):
            previous = totals(entries, previous_start, previous_end)

    current_expense = month_expense
    daily_average = Decimal(0)
    projected_expense = month_expense
    projected_balance = month_income - month_expense
    alert_message = None
    current_day = 1
    
    if target_month == today.month and target_year == today.year:
        current_day = today.day
        projection = project(entries, today, months=0)
        month_forecast = projection.current_month
        left = rest_of_month(entries, projection, today)
        current_expense = db.scalar(
            select(func.sum(Transaction.amount))
            .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
            .where(Transaction.date >= first_day)
            .where(Transaction.date <= today)
        ) or Decimal(0)
        daily_average = current_expense / current_day
        projected_expense = month_forecast.expense
        projected_balance = month_forecast.income - month_forecast.expense

        if projected_balance < 0:
            alert_message = "Atenção: A previsão é que suas despesas do mês superem suas receitas."
        elif month_income > 0 and current_expense > (month_income * Decimal('0.8')):
            alert_message = "Cuidado: Você já gastou mais de 80% da sua receita deste mês."

    forecast = ForecastInfo(
        current_day=current_day, days_in_month=calendar.monthrange(target_year, target_month)[1],
        current_expense=current_expense, daily_average=round(daily_average, 2), projected_expense=round(projected_expense, 2),
        projected_balance=round(projected_balance, 2), alert_message=alert_message
    )

    return DashboardSummary(
        expenses_by_category=expenses_by_category, monthly_summary=monthly_summary,
        month_income=month_income, month_expense=month_expense,
        done=MonthTotals(income=done.income, expense=done.expense),
        left=MonthTotals(income=left.income, expense=left.expense),
        previous=MonthTotals(income=previous.income, expense=previous.expense) if previous else None,
        forecast=forecast, total_invested=total_invested(db)
    )


@router.get("/wealth", response_model=AnnualWealthSummary)
def get_annual_wealth(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
    year: int | None = Query(None, ge=2000, le=2100),
):
    year = year if year is not None else today.year
    entries = load_entries(db)

    in_year = [e for e in entries if e.date.year == year]
    total_income = sum((e.amount for e in in_year if e.type == TransactionType.INCOME), Decimal(0))
    total_expense = sum((e.amount for e in in_year if e.type == TransactionType.EXPENSE), Decimal(0))

    months_to_december = max(0, (year - today.year) * 12 + 12 - today.month)
    projection = project(
        entries, today, months=months_to_december, balance_offset=balance_offset(db)
    )
    current_cash = projection.current_balance

    if year < today.year:
        # Ano encerrado: não há o que projetar, vale o que foi registrado.
        projected_income, projected_expense = total_income, total_expense
        projected_cash = sum(
            (e.amount if e.type == TransactionType.INCOME else -e.amount
             for e in entries if e.date.year <= year),
            Decimal(0),
        ) + balance_offset(db, until=date(year, 12, 31))
    else:
        forecast = [m for m in [projection.current_month, *projection.months] if m.year == year]
        projected_income = sum((m.income for m in forecast), Decimal(0))
        projected_expense = sum((m.expense for m in forecast), Decimal(0))
        projected_cash = forecast[-1].balance
        if year == today.year:
            # Os meses já encerrados deste ano entram pelo valor registrado.
            closed = [e for e in in_year if e.date.month < today.month]
            projected_income += sum((e.amount for e in closed if e.type == TransactionType.INCOME), Decimal(0))
            projected_expense += sum((e.amount for e in closed if e.type == TransactionType.EXPENSE), Decimal(0))

    return AnnualWealthSummary(
        year=year, total_income=total_income, total_expense=total_expense,
        current_cash=current_cash, projected_cash=projected_cash, total_invested=total_invested(db),
        projected_annual_income=projected_income,
        projected_annual_expense=projected_expense, projected_annual_savings=projected_income - projected_expense
    )


@router.get("/cashflow", response_model=CashflowForecast)
def get_cashflow_forecast(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
    months: int = Query(6, ge=1, le=12),
):
    projection = project(
        load_entries(db), today, months=months, balance_offset=balance_offset(db)
    )
    return CashflowForecast(
        current_balance=projection.current_balance,
        forecast=[
            CashflowMonth(month=m.label, income=m.income, expense=m.expense, balance=m.balance)
            for m in projection.months
        ],
    )


def to_projection_response(projection: Projection, average_income: Decimal, alert_template: str) -> ProjectionResponse:
    return ProjectionResponse(
        current_balance=projection.current_balance,
        average_monthly_net=average_income - projection.average_expense,
        history_months=projection.history_months,
        projection=[
            ProjectionMonth(
                month=m.label, projected_balance=m.balance,
                projected_income=m.income, projected_expense=m.expense,
                alert_message=alert_template.format(month=m.label) if m.balance < 0 else None,
            )
            for m in projection.months
        ],
    )


def current_projection_response(entries: list[Entry], today: date, offset: Decimal) -> ProjectionResponse:
    projection = project(entries, today, balance_offset=offset)
    return to_projection_response(
        projection, projection.average_income,
        "Atenção: Projeção de saldo negativo em {month}. Reveja seus gastos.",
    )


@router.get("/projection", response_model=ProjectionResponse)
def get_12_month_projection(db: Annotated[Session, Depends(get_db)], today: Today):
    return current_projection_response(load_entries(db), today, balance_offset(db))


@router.get("/recurring-expenses", response_model=RecurringExpensesResponse)
def get_recurring_expenses(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
):
    """
    Identifica gastos recorrentes nos últimos 3 meses completos e no atual.
    """
    index = today.year * 12 + today.month - 1 - 3
    start_date = date(index // 12, index % 12 + 1, 1)

    # 1. Agrupa as despesas por descrição e conta em quantos meses distintos elas apareceram
    month_col = func.to_char(Transaction.date, 'YYYY-MM')
    
    stmt = (
        select(
            func.lower(Transaction.description).label("description"),
            # Gasto por mês, não por compra: 4 idas ao mercado contam juntas.
            (func.sum(Transaction.amount) / func.count(func.distinct(month_col))).label("avg_amount"),
            func.count(func.distinct(month_col)).label("months_count"),
            func.max(Transaction.date).label("last_date"),
            Category.name.label("category_name"),
            Category.color.label("category_color")
        )
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
        .where(Transaction.date >= start_date)
        .where(Transaction.date <= today)
        .group_by(func.lower(Transaction.description), Category.name, Category.color)
        .having(func.count(func.distinct(month_col)) >= 2) # Apareceu em pelo menos 2 meses
        .order_by(func.sum(Transaction.amount).desc())
    )

    results = db.execute(stmt).all()

    recurring_expenses = []
    total_monthly = Decimal(0)

    for row in results:
        # Calcula a próxima data estimada (última data + 1 mês)
        last_date = row.last_date
        next_month = last_date.month + 1
        next_year = last_date.year
        if next_month > 12:
            next_month = 1
            next_year += 1
            
        # Lida com fim de mês (ex: 31/01 + 1 mês = 28/02)
        last_day_of_next_month = calendar.monthrange(next_year, next_month)[1]
        next_day = min(last_date.day, last_day_of_next_month)
        next_date = date(next_year, next_month, next_day)

        avg_amount = round(Decimal(row.avg_amount or 0), 2)
        total_monthly += avg_amount

        recurring_expenses.append(
            RecurringExpense(
                description=row.description.capitalize(),
                average_amount=avg_amount,
                category_name=row.category_name or "Sem categoria",
                category_color=row.category_color or "#94a3b8",
                next_estimated_date=next_date,
                months_detected=row.months_count
            )
        )

    return RecurringExpensesResponse(
        total_monthly=total_monthly,
        expenses=recurring_expenses
    )
    
@router.get("/insights", response_model=InsightsResponse)
def get_insights(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
):
    """
    Compara os gastos do mês atual com o mês anterior e gera insights automáticos.
    """
    first_day_current, last_day_current, first_day_prev, last_day_prev, period_label = comparison_periods(month, year, today)

    # Busca gastos agrupados por categoria (Atual)
    stmt_current = (
        select(Category.name, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
        .where(Transaction.date >= first_day_current).where(Transaction.date <= last_day_current)
        .group_by(Category.name)
    )
    res_current = {row.name: Decimal(row.total) for row in db.execute(stmt_current).all()}

    # Busca gastos agrupados por categoria (Anterior)
    stmt_prev = (
        select(Category.name, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
        .where(Transaction.date >= first_day_prev).where(Transaction.date <= last_day_prev)
        .group_by(Category.name)
    )
    res_prev = {row.name: Decimal(row.total) for row in db.execute(stmt_prev).all()}

    insights = []

    # Compara as categorias que tiveram gasto neste mês
    for cat_name, current_total in res_current.items():
        prev_total = res_prev.get(cat_name, Decimal(0))
        
        # Se a categoria teve gasto no mês passado e este mês também
        if prev_total > 0:
            diff = current_total - prev_total
            pct_change = (diff / prev_total) * 100
            
            if pct_change > 20: # Aumento maior que 20%
                insights.append(InsightItem(
                    type="warning",
                    title=f"Aumento em {cat_name}",
                    description=f"Você gastou {pct_change:.0f}% a mais com {cat_name} do que no {period_label} (R$ {current_total} vs R$ {prev_total}).",
                    category=cat_name
                ))
            elif pct_change < -15: # Economia maior que 15%
                insights.append(InsightItem(
                    type="success",
                    title=f"Economia em {cat_name}",
                    description=f"Parabéns! Você economizou {abs(pct_change):.0f}% em {cat_name} em relação ao {period_label}.",
                    category=cat_name
                ))
        elif current_total > 500: # Gastos novos muito altos em categorias que não existiam no mês anterior
             insights.append(InsightItem(
                type="info",
                title=f"Novo gasto em {cat_name}",
                description=f"Você teve R$ {current_total} em gastos com {cat_name} este mês. Fique de olho!",
                category=cat_name
            ))

    # Se não houver dados suficientes, envia uma mensagem padrão
    if not insights:
        insights.append(InsightItem(
            type="info",
            title="Tudo sob controle",
            description=f"Não detectamos variações bruscas nos seus gastos em relação ao {period_label}.",
            category="Geral"
        ))

    return InsightsResponse(insights=insights)

@router.post("/simulate-income", response_model=IncomeSimulationResponse)
def simulate_income(
    payload: IncomeSimulationRequest,
    db: Annotated[Session, Depends(get_db)],
    today: Today,
):
    entries = load_entries(db)
    offset = balance_offset(db)
    simulated = project(entries, today, simulated_income=payload.simulated_income, balance_offset=offset)

    return IncomeSimulationResponse(
        current_projection=current_projection_response(entries, today, offset),
        simulated_projection=to_projection_response(
            simulated, payload.simulated_income,
            "Alerta: Saldo negativo em {month} com esta renda.",
        ),
    )


@router.get("/expense-increases", response_model=ExpenseIncreasesResponse)
def get_expense_increases(
    db: Annotated[Session, Depends(get_db)],
    today: Today,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
):
    """
    Compara os gastos do mês atual com o mês anterior e retorna as categorias
    onde houve um AUMENTO de despesas.
    """
    first_day_current, last_day_current, first_day_prev, last_day_prev, _ = comparison_periods(month, year, today)

    # 1. Busca os gastos do mês atual por categoria
    stmt_current = (
        select(Category.name, Category.color, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
        .where(Transaction.date >= first_day_current).where(Transaction.date <= last_day_current)
        .group_by(Category.name, Category.color)
    )
    current_data = db.execute(stmt_current).all()

    # 2. Busca os gastos do mês anterior por categoria
    stmt_prev = (
        select(Category.name, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE, ~Transaction.own_transfer)
        .where(Transaction.date >= first_day_prev).where(Transaction.date <= last_day_prev)
        .group_by(Category.name)
    )
    prev_data = {row.name: Decimal(row.total) for row in db.execute(stmt_prev).all()}

    increases = []

    # 3. Compara os dados
    for row in current_data:
        cat_name = row.name
        current_amount = Decimal(row.total)
        previous_amount = prev_data.get(cat_name, Decimal(0))

        # Se gastou MAIS que no mês passado, adiciona na lista
        if current_amount > previous_amount:
            difference = current_amount - previous_amount
            
            # Evita mostrar diferenças muito pequenas (ex: R$ 0,50) para não poluir
            if difference > 10:
                if previous_amount > 0:
                    percentage = float((difference / previous_amount) * 100)
                else:
                    percentage = 100.0 # Se não existia gasto antes, consideramos 100% de aumento

                increases.append(
                    ExpenseIncrease(
                        category_name=cat_name,
                        category_color=row.color,
                        current_amount=current_amount,
                        previous_amount=previous_amount,
                        difference=difference,
                        percentage=round(percentage, 1)
                    )
                )

    # Ordena do maior aumento em R$ para o menor
    increases.sort(key=lambda x: x.difference, reverse=True)

    return ExpenseIncreasesResponse(increases=increases)