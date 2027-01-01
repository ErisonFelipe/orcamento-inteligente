export interface InvestmentDetails {
  /** Renda fixa, como "104% do CDI". */
  rate?: string | null;
  liquidity?: "daily" | "maturity" | null;
  maturity?: string | null;
  /** Ações ou cotas. */
  quantity?: string | null;
}

export interface InvestmentCreate extends InvestmentDetails {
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

export interface InvestmentUpdate extends InvestmentDetails {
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
  rate: string | null;
  liquidity: "daily" | "maturity" | null;
  maturity: string | null;
  quantity: string | null;
  /** A aplicação inicial, sem as movimentações posteriores. */
  opening_amount: string;
  /** Lucro das vendas e proventos que saíram do investimento. */
  realized_profit: string;
  sold_cost: string;
  pending_debit: string;
  date: string;
  created_at: string;
  updated_at: string;
}

export interface InvestmentListResult {
  items: InvestmentRead[];
  total: number;
}

export interface AporteCreate {
  date: string;
  /** Dinheiro novo. Zero para usar só o caixa. */
  amount: string;
  origin: "debited" | "pending" | "owned";
  items: (InvestmentDetails & { name: string; type: string; amount: string })[];
}

export type MoveKind = "contribution" | "withdrawal" | "income"
export type MoveRoute = "account" | "pending" | "cash" | "position" | "none"

export interface EventCreate {
  kind: MoveKind;
  route: MoveRoute;
  date: string;
  amount: string;
  quantity?: string | null;
  everything?: boolean;
}

export interface InvestmentEvent {
  id: number;
  kind: MoveKind | "valuation";
  route: MoveRoute;
  date: string;
  amount: string;
  cost_change: string;
  quantity_change: string;
}
