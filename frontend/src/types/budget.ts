export type BudgetStatus = "no_limit" | "ok" | "warning" | "exceeded"

export interface BudgetItem {
  category_id: number
  category_name: string
  category_color: string
  monthly_limit: string | null
  spent: string
  projected: string
  status: BudgetStatus
  average: string | null
  suggested_limit: string | null
}

export interface BudgetOverview {
  total_limit: string
  total_spent: string
  total_projected: string
  uncategorized_spent: string
  items: BudgetItem[]
}
