export interface CategoryExpense {
  category_id: number | null;
  name: string;
  color: string;
  total: string;
}

export interface MonthlySummary {
  month: string;
  income: string;
  expense: string;
}

export interface ForecastInfo {
  current_day: number;
  days_in_month: number;
  current_expense: string;
  daily_average: string;
  projected_expense: string;
  projected_balance: string;
  alert_message: string | null;
}

export interface MonthTotals {
  income: string;
  expense: string;
}

export interface DashboardSummary {
  expenses_by_category: CategoryExpense[];
  monthly_summary: MonthlySummary[];
  month_income: string;
  month_expense: string;
  /** Até hoje. */
  done: MonthTotals;
  /** O que ainda deve acontecer até o fim do mês. */
  left: MonthTotals;
  /** O mesmo período do mês anterior; null se os registros não o cobrem. */
  previous: MonthTotals | null;
  forecast: ForecastInfo | null;
  total_invested: string;
}

export interface AnnualWealthSummary {
  year: number;
  total_income: string;
  total_expense: string;
  current_cash: string;
  projected_cash: string;
  total_invested: string;
  projected_annual_income: string;
  projected_annual_expense: string;
  projected_annual_savings: string;
}

export interface ProjectionMonth {
  month: string;
  projected_balance: string;
  projected_income: string;
  projected_expense: string;
  alert_message: string | null;
}

export interface ProjectionResponse {
  current_balance: string;
  average_monthly_net: string;
  /** Meses completos em que as médias se baseiam. */
  history_months: number;
  projection: ProjectionMonth[];
}
