"""
Endpoints para o Dashboard (dados agregados, previsão e patrimônio).
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, case
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.category import Category
from app.models.transaction import Transaction, TransactionType
from app.models.investment import Investment
from app.schemas.dashboard import (
    CategoryExpense, 
    DashboardSummary, 
    MonthlySummary, 
    ForecastInfo,
    AnnualWealthSummary, 
    InsightsResponse, 
    InsightItem, 
    IncomeSimulationRequest, 
    IncomeSimulationResponse, 
    ProjectionResponse, 
    CashflowForecast, 
    CashflowMonth,
    ProjectionResponse, 
    ProjectionMonth, 
    RecurringExpensesResponse, 
    RecurringExpense,
    ExpenseIncreasesResponse,
    ExpenseIncrease,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    db: Annotated[Session, Depends(get_db)],
    month: int | None = Query(None, ge=1, le=12),
    year: int | None = Query(None),
):
    today = date.today()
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
        .where(Transaction.type == TransactionType.EXPENSE)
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

    total_invested_stmt = select(
        func.sum(case((Investment.current_value.isnot(None), Investment.current_value), else_=Investment.amount))
    )
    total_invested = db.scalar(total_invested_stmt) or Decimal(0)

    if total_invested > 0:
        expenses_by_category.append(
            CategoryExpense(category_id=None, name="Investimentos", color="#8b5cf6", total=total_invested)
        )

    stmt_monthly = (
        select(
            func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"),
            func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
        )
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
        .group_by(month_col).order_by(month_col.asc())
    )
    history_result = db.execute(stmt_history).all()
    monthly_summary = [MonthlySummary(month=row.month, income=row.income, expense=row.expense) for row in history_result]

    daily_average = Decimal(0)
    projected_expense = month_expense
    projected_balance = month_income - month_expense
    alert_message = None
    current_day = 1
    
    if target_month == today.month and target_year == today.year:
        current_day = today.day
        days_in_month = calendar.monthrange(target_year, target_month)[1]
        daily_average = month_expense / current_day if current_day > 0 else Decimal(0)
        projected_expense = daily_average * days_in_month
        projected_balance = month_income - projected_expense

        if projected_balance < 0:
            alert_message = "Atenção: No ritmo atual de gastos, seu saldo ficará negativo até o fim do mês."
        elif month_income > 0 and month_expense > (month_income * Decimal('0.8')):
            alert_message = "Cuidado: Você já gastou mais de 80% da sua receita deste mês."

    forecast = ForecastInfo(
        current_day=current_day, days_in_month=calendar.monthrange(target_year, target_month)[1],
        daily_average=round(daily_average, 2), projected_expense=round(projected_expense, 2),
        projected_balance=round(projected_balance, 2), alert_message=alert_message
    )

    return DashboardSummary(
        expenses_by_category=expenses_by_category, monthly_summary=monthly_summary,
        forecast=forecast, total_invested=total_invested
    )


@router.get("/wealth", response_model=AnnualWealthSummary)
def get_annual_wealth(db: Annotated[Session, Depends(get_db)], year: int = date.today().year):
    today = date.today()
    
    stmt_current = select(func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount))).where(Transaction.date <= today)
    current_cash = db.scalar(stmt_current) or Decimal(0)

    first_day = date(year, 1, 1)
    last_day = date(year, 12, 31)
    
    stmt_future = select(func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount))).where(Transaction.date > today).where(Transaction.date >= first_day).where(Transaction.date <= last_day)
    future_cash = db.scalar(stmt_future) or Decimal(0)
    projected_cash = current_cash + future_cash

    stmt_year = select(
        func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"),
        func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
    ).where(Transaction.date >= first_day).where(Transaction.date <= last_day)
    res_year = db.execute(stmt_year).first()
    total_income = Decimal(res_year.income or 0)
    total_expense = Decimal(res_year.expense or 0)

    stmt_investments = select(func.sum(case((Investment.current_value.isnot(None), Investment.current_value), else_=Investment.amount)))
    total_invested = Decimal(db.scalar(stmt_investments) or 0)

    net_worth = current_cash + total_invested

    projected_income = total_income
    projected_expense = total_expense
    if year == today.year and today.month > 0:
        projected_income = (total_income / today.month) * 12
        projected_expense = (total_expense / today.month) * 12

    projected_savings = projected_income - projected_expense

    return AnnualWealthSummary(
        year=year, total_income=total_income, total_expense=total_expense,
        current_cash=current_cash, projected_cash=projected_cash, total_invested=total_invested,
        net_worth=net_worth, projected_annual_income=round(projected_income, 2),
        projected_annual_expense=round(projected_expense, 2), projected_annual_savings=round(projected_savings, 2)
    )


@router.get("/cashflow", response_model=CashflowForecast)
def get_cashflow_forecast(db: Annotated[Session, Depends(get_db)], months: int = Query(6, ge=1, le=12)):
    today = date.today()
    
    # 1. Saldo Atual
    stmt_past = select(func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount))).where(Transaction.date <= today)
    current_balance = db.scalar(stmt_past) or Decimal(0)

    # 2. Média dos últimos 3 meses (para projetar meses sem contas agendadas)
    start_avg = today - timedelta(days=90)
    stmt_avg = select(
        func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"),
        func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
    ).where(Transaction.date >= start_avg).where(Transaction.date <= today)
    
    res_avg = db.execute(stmt_avg).first()
    avg_income = Decimal(res_avg.income or 0) / 3
    avg_expense = Decimal(res_avg.expense or 0) / 3

    # 3. Contas Futuras Agendadas
    future_month_col = func.to_char(Transaction.date, 'YYYY-MM').label('month')
    stmt_future = (
        select(
            future_month_col, 
            func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"), 
            func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
        )
        .where(Transaction.date > today)
        .group_by(future_month_col)
    )
    future_result = db.execute(stmt_future).all()
    future_dict = {row.month: (Decimal(row.income or 0), Decimal(row.expense or 0)) for row in future_result}

    forecast_list = []
    running_balance = current_balance
    current_y, current_m = today.year, today.month

    for _ in range(months):
        current_m += 1
        if current_m > 12:
            current_m = 1
            current_y += 1
        month_str = f"{current_y}-{current_m:02d}"
        
        # Soma a média com as contas agendadas para o mês
        scheduled_inc, scheduled_exp = future_dict.get(month_str, (Decimal(0), Decimal(0)))
        proj_income = avg_income + scheduled_inc
        proj_expense = avg_expense + scheduled_exp
        
        running_balance += (proj_income - proj_expense)
        
        forecast_list.append(
            CashflowMonth(
                month=month_str, 
                income=proj_income,
                expense=proj_expense,
                balance=running_balance
            )
        )

    return CashflowForecast(current_balance=current_balance, forecast=forecast_list)


@router.get("/projection", response_model=ProjectionResponse)
def get_12_month_projection(db: Annotated[Session, Depends(get_db)]):
    today = date.today()
    stmt_current = select(func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount))).where(Transaction.date <= today)
    current_balance = db.scalar(stmt_current) or Decimal(0)

    start_avg = today - timedelta(days=90)
    stmt_avg = select(
        func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"),
        func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
    ).where(Transaction.date >= start_avg).where(Transaction.date <= today)
    
    res_avg = db.execute(stmt_avg).first()
    avg_income = Decimal(res_avg.income or 0) / 3
    avg_expense = Decimal(res_avg.expense or 0) / 3
    avg_net = avg_income - avg_expense

    future_month_col = func.to_char(Transaction.date, 'YYYY-MM').label('month')
    stmt_future = (
        select(future_month_col, func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"), func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense"))
        .where(Transaction.date > today).group_by(future_month_col)
    )
    future_res = db.execute(stmt_future).all()
    future_dict = {row.month: (Decimal(row.income or 0), Decimal(row.expense or 0)) for row in future_res}

    projection_list = []
    running_balance = current_balance
    current_y, current_m = today.year, today.month

    for _ in range(12):
        current_m += 1
        if current_m > 12:
            current_m = 1
            current_y += 1
        month_str = f"{current_y}-{current_m:02d}"
        
        proj_income = avg_income
        proj_expense = avg_expense
        
        if month_str in future_dict:
            scheduled_inc, scheduled_exp = future_dict[month_str]
            proj_income += scheduled_inc
            proj_expense += scheduled_exp

        running_balance += (proj_income - proj_expense)
        
        alert = None
        if running_balance < 0:
            alert = f"Atenção: Projeção de saldo negativo em {month_str}. Reveja seus gastos."

        projection_list.append(ProjectionMonth(
            month=month_str, projected_balance=running_balance,
            projected_income=proj_income, projected_expense=proj_expense, alert_message=alert
        ))

    return ProjectionResponse(current_balance=current_balance, average_monthly_net=avg_net, projection=projection_list)

@router.get("/recurring-expenses", response_model=RecurringExpensesResponse)
def get_recurring_expenses(
    db: Annotated[Session, Depends(get_db)],
):
    """
    Identifica gastos recorrentes baseado no histórico dos últimos 90 dias.
    """
    today = date.today()
    start_date = today - timedelta(days=90)

    # 1. Agrupa as despesas por descrição e conta em quantos meses distintos elas apareceram
    month_col = func.to_char(Transaction.date, 'YYYY-MM')
    
    stmt = (
        select(
            func.lower(Transaction.description).label("description"),
            func.avg(Transaction.amount).label("avg_amount"),
            func.count(func.distinct(month_col)).label("months_count"),
            func.max(Transaction.date).label("last_date"),
            Category.name.label("category_name"),
            Category.color.label("category_color")
        )
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE)
        .where(Transaction.date >= start_date)
        .group_by(func.lower(Transaction.description), Category.name, Category.color)
        .having(func.count(func.distinct(month_col)) >= 2) # Apareceu em pelo menos 2 meses
        .order_by(func.avg(Transaction.amount).desc())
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
        import calendar
        last_day_of_next_month = calendar.monthrange(next_year, next_month)[1]
        next_day = min(last_date.day, last_day_of_next_month)
        next_date = date(next_year, next_month, next_day)

        avg_amount = Decimal(row.avg_amount or 0)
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
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
):
    """
    Compara os gastos do mês atual com o mês anterior e gera insights automáticos.
    """
    # Mês Atual
    first_day_current = date(year, month, 1)
    last_day_current = date(year, month, calendar.monthrange(year, month)[1])
    
    # Mês Anterior
    if month == 1:
        prev_month, prev_year = 12, year - 1
    else:
        prev_month, prev_year = month - 1, year
        
    first_day_prev = date(prev_year, prev_month, 1)
    last_day_prev = date(prev_year, prev_month, calendar.monthrange(prev_year, prev_month)[1])

    # Busca gastos agrupados por categoria (Atual)
    stmt_current = (
        select(Category.name, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE)
        .where(Transaction.date >= first_day_current).where(Transaction.date <= last_day_current)
        .group_by(Category.name)
    )
    res_current = {row.name: Decimal(row.total) for row in db.execute(stmt_current).all()}

    # Busca gastos agrupados por categoria (Anterior)
    stmt_prev = (
        select(Category.name, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE)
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
                    description=f"Você gastou {pct_change:.0f}% a mais com {cat_name} do que no mês passado (R$ {current_total} vs R$ {prev_total}).",
                    category=cat_name
                ))
            elif pct_change < -15: # Economia maior que 15%
                insights.append(InsightItem(
                    type="success",
                    title=f"Economia em {cat_name}",
                    description=f"Parabéns! Você economizou {abs(pct_change):.0f}% em {cat_name} em relação ao mês passado.",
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
            description="Não detectamos variações bruscas nos seus gastos em relação ao mês passado.",
            category="Geral"
        ))

    return InsightsResponse(insights=insights)

@router.post("/simulate-income", response_model=IncomeSimulationResponse)
def simulate_income(
    payload: IncomeSimulationRequest,
    db: Annotated[Session, Depends(get_db)],
):
    # 1. Pega a projeção atual (real) chamando a função que já criamos
    current_projection = get_12_month_projection(db)
    
    # 2. Calcula o saldo atual
    today = date.today()
    stmt_current = select(func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=-Transaction.amount))).where(Transaction.date <= today)
    current_balance = db.scalar(stmt_current) or Decimal(0)

    # 3. Pega a média de despesas dos últimos 90 dias
    start_avg = today - timedelta(days=90)
    stmt_avg = select(
        func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense")
    ).where(Transaction.date >= start_avg).where(Transaction.date <= today)
    res_avg = db.execute(stmt_avg).first()
    avg_expense = Decimal(res_avg.expense or 0) / 3

    # 4. Busca contas agendadas
    future_month_col = func.to_char(Transaction.date, 'YYYY-MM').label('month')
    stmt_future = (
        select(future_month_col, 
               func.sum(case((Transaction.type == TransactionType.INCOME, Transaction.amount), else_=0)).label("income"), 
               func.sum(case((Transaction.type == TransactionType.EXPENSE, Transaction.amount), else_=0)).label("expense"))
        .where(Transaction.date > today).group_by(future_month_col)
    )
    future_dict = {row.month: (Decimal(row.income or 0), Decimal(row.expense or 0)) for row in db.execute(stmt_future).all()}

    # 5. Monta a projeção simulada
    simulated_list = []
    running_balance = current_balance
    current_y, current_m = today.year, today.month
    simulated_income = Decimal(payload.simulated_income)

    for _ in range(12):
        current_m += 1
        if current_m > 12:
            current_m = 1
            current_y += 1
        month_str = f"{current_y}-{current_m:02d}"
        
        proj_income = simulated_income # AQUI ESTÁ A DIFERENÇA: usamos o valor simulado
        proj_expense = avg_expense
        
        if month_str in future_dict:
            scheduled_inc, scheduled_exp = future_dict[month_str]
            proj_income += scheduled_inc # Soma contas extras agendadas
            proj_expense += scheduled_exp

        running_balance += (proj_income - proj_expense)
        
        alert = None
        if running_balance < 0:
            alert = f"Alerta: Saldo negativo em {month_str} com esta renda."

        simulated_list.append(ProjectionMonth(
            month=month_str, projected_balance=running_balance,
            projected_income=proj_income, projected_expense=proj_expense, alert_message=alert
        ))

    return IncomeSimulationResponse(
        current_projection=current_projection,
        simulated_projection=ProjectionResponse(
            current_balance=current_balance,
            average_monthly_net=simulated_income - avg_expense,
            projection=simulated_list
        )
    )
    
@router.get("/expense-increases", response_model=ExpenseIncreasesResponse)
def get_expense_increases(
    db: Annotated[Session, Depends(get_db)],
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
):
    """
    Compara os gastos do mês atual com o mês anterior e retorna as categorias
    onde houve um AUMENTO de despesas.
    """
    # Define as datas do mês atual
    first_day_current = date(year, month, 1)
    last_day_current = date(year, month, calendar.monthrange(year, month)[1])
    
    # Define as datas do mês anterior
    if month == 1:
        prev_month, prev_year = 12, year - 1
    else:
        prev_month, prev_year = month - 1, year
        
    first_day_prev = date(prev_year, prev_month, 1)
    last_day_prev = date(prev_year, prev_month, calendar.monthrange(prev_year, prev_month)[1])

    # 1. Busca os gastos do mês atual por categoria
    stmt_current = (
        select(Category.name, Category.color, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE)
        .where(Transaction.date >= first_day_current).where(Transaction.date <= last_day_current)
        .group_by(Category.name, Category.color)
    )
    current_data = db.execute(stmt_current).all()

    # 2. Busca os gastos do mês anterior por categoria
    stmt_prev = (
        select(Category.name, func.sum(Transaction.amount).label("total"))
        .select_from(Transaction).join(Category, Transaction.category_id == Category.id)
        .where(Transaction.type == TransactionType.EXPENSE)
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