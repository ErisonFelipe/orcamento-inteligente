export interface CategoryCut {
  category_id: number
  percent: string
}

export interface Purchase {
  price: string
  down_payment: string
  installments: number
  monthly_interest: string
  monthly_cost: string
}

export interface SimulationRequest {
  months: number
  income: string | null
  cuts: CategoryCut[]
  purchase: Purchase | null
}

export interface SimulationMonth {
  month: string
  current_balance: string
  simulated_balance: string
}

export interface SimulationResponse {
  months: SimulationMonth[]
  final_difference: string
  cuts_savings: string
  installment_amount: string | null
  total_interest: string | null
  lowest_balance: string
  lowest_balance_month: string
  first_negative_month: string | null
}

export interface CutSuggestion {
  category_id: number
  category_name: string
  category_color: string
  monthly_average: string
  percent: number
  yearly_savings: string
}
