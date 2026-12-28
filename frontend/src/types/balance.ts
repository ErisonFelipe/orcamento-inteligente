export type BalanceKind = "asset" | "liability"
export type WealthLevel = "unknown" | "negative" | "starting" | "building" | "comfortable" | "rich"

export interface BalanceItemWrite {
  kind: BalanceKind
  name: string
  value: string
  monthly_flow: string
  next_due: string | null
}

export interface BalanceLine {
  id: number | null
  name: string
  value: string
  monthly_flow: string
  /** Próxima parcela lançada nas transações. */
  next_due: string | null
  installments_left: number
}

export interface BalanceSheet {
  assets: BalanceLine[]
  liabilities: BalanceLine[]
  total_assets: string
  total_liabilities: string
  net_worth: string
  monthly_income: string
  monthly_expense: string
  monthly_result: string
  positive_flow: string
  negative_flow: string
  verdict: { level: WealthLevel; months_covered: string | null; target: string | null }
}
