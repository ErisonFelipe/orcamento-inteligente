export interface InvestmentCreate {
  name: string;
  type: string;
  amount: string;
  date: string;
  current_value?: string | null;
  /** Quanto saiu da conta corrente. Sem valor, o aporte inteiro. */
  from_account?: string | null;
  /** Quanto ainda vai sair da conta. Não mexe no saldo até a baixa. */
  pending_debit?: string;
}

export interface InvestmentUpdate {
  name?: string;
  type?: string;
  amount?: string;
  date?: string;
  current_value?: string | null;
  /** Quanto saiu da conta corrente. Sem valor, o aporte inteiro. */
  from_account?: string | null;
  /** Quanto ainda vai sair da conta. Não mexe no saldo até a baixa. */
  pending_debit?: string;
}

export interface InvestmentRead {
  id: number;
  name: string;
  type: string;
  amount: string;
  current_value: string | null;
  from_account: string;
  pending_debit: string;
  date: string;
  created_at: string;
  updated_at: string;
}

export interface InvestmentListResult {
  items: InvestmentRead[];
  total: number;
}

export interface InvestmentBulkCreate {
  items: InvestmentCreate[];
}