"""
Schemas para os dados agregados do Dashboard.
"""

from decimal import Decimal
from pydantic import BaseModel, Field
from datetime import date

class CategoryExpense(BaseModel):
    category_id: int | None
    name: str
    color: str
    total: Decimal


class MonthlySummary(BaseModel):
    month: str
    income: Decimal
    expense: Decimal


class ForecastInfo(BaseModel):
    current_day: int
    days_in_month: int
    current_expense: Decimal
    daily_average: Decimal
    projected_expense: Decimal
    projected_balance: Decimal
    alert_message: str | None


class MonthTotals(BaseModel):
    income: Decimal
    expense: Decimal


class DashboardSummary(BaseModel):
    expenses_by_category: list[CategoryExpense]
    monthly_summary: list[MonthlySummary]
    month_income: Decimal
    month_expense: Decimal
    # O mês dividido em dois: até hoje e o que ainda deve acontecer.
    done: MonthTotals
    left: MonthTotals
    # O mesmo período do mês anterior (o mês inteiro, se este já terminou).
    # None se não há registros desde o começo dele.
    previous: MonthTotals | None
    forecast: ForecastInfo | None
    total_invested: Decimal


class AnnualWealthSummary(BaseModel):
    year: int
    total_income: Decimal
    total_expense: Decimal
    current_cash: Decimal
    projected_cash: Decimal
    total_invested: Decimal
    projected_annual_income: Decimal
    projected_annual_expense: Decimal
    projected_annual_savings: Decimal


class CashflowMonth(BaseModel):
    month: str
    income: Decimal  
    expense: Decimal 
    balance: Decimal


class CashflowForecast(BaseModel):
    current_balance: Decimal
    forecast: list[CashflowMonth]


class ProjectionMonth(BaseModel):
    month: str
    projected_balance: Decimal
    projected_income: Decimal
    projected_expense: Decimal
    alert_message: str | None = None


class ProjectionResponse(BaseModel):
    current_balance: Decimal
    average_monthly_net: Decimal
    history_months: int  # meses completos em que as médias se baseiam
    projection: list[ProjectionMonth]
    
class RecurringExpense(BaseModel):
    description: str
    average_amount: Decimal
    category_name: str | None
    category_color: str | None
    next_estimated_date: date
    months_detected: int

class RecurringExpensesResponse(BaseModel):
    total_monthly: Decimal
    expenses: list[RecurringExpense]
    
class InsightItem(BaseModel):
    type: str # "warning", "success", "info"
    title: str
    description: str
    category: str

class InsightsResponse(BaseModel):
    insights: list[InsightItem]
    
class IncomeSimulationRequest(BaseModel):
    simulated_income: Decimal = Field(ge=0)

class IncomeSimulationResponse(BaseModel):
    current_projection: ProjectionResponse
    simulated_projection: ProjectionResponse
    
class ExpenseIncrease(BaseModel):
    category_name: str
    category_color: str
    current_amount: Decimal
    previous_amount: Decimal
    difference: Decimal
    percentage: float

class ExpenseIncreasesResponse(BaseModel):
    increases: list[ExpenseIncrease]