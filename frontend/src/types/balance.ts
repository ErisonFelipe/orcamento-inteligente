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
  /** Saldo em conta, com sinal. */
  cash: string
  /** Se o saldo já foi conferido com o banco, pelo extrato ou digitado. */
  cash_is_set: boolean
  /** Receitas que ainda devem entrar neste mês, lançadas ou esperadas. */
  month_income_left: string
  monthly_income: string
  monthly_expense: string
  monthly_result: string
  positive_flow: string
  negative_flow: string
  verdict: { level: WealthLevel; months_covered: string | null; target: string | null }
  /** Só com patrimônio negativo. `months` é null se ele não chega a zero em 30 anos. */
  breakeven: { has_history: boolean; months: number | null } | null
}
