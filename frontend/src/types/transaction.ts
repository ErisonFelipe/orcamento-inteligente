import type { CategoryRead } from "./category"

export type TransactionType = "income" | "expense";

export interface TransactionCreate {
  description: string;
  amount: string;
  type: TransactionType;
  category_id?: number | null; // Mudou de string para number
  account?: string | null;
  date: string;
}

export interface TransactionUpdate {
  description?: string;
  amount?: string;
  type?: TransactionType;
  category_id?: number | null; // Mudou de string para number
  account?: string | null;
  date?: string;
}

export interface TransactionRead {
  id: number;
  description: string;
  /** Quem ou o quê, sem os dados bancários da descrição. */
  title: string;
  /** Como o dinheiro se moveu, por exemplo "Pix enviado". */
  detail: string | null;
  /** Dinheiro trocando de conta do mesmo dono: não é receita nem despesa. */
  own_transfer: boolean;
  amount: string;
  type: TransactionType;
  category_id: number | null;
  category: CategoryRead | null; // Objeto aninhado que o backend envia
  /** Banco ou conta por onde o dinheiro passou, se informado. */
  account: string | null;
  date: string;
  created_at: string;
  updated_at: string;
}

export type PaymentMethod = "pix" | "transfer" | "debit" | "credit" | "boleto";
export type TransactionSort = "date_desc" | "date_asc" | "amount_desc" | "amount_asc" | "category" | "description";

/** Os nomes são os mesmos da URL e da API. Listas trazem qualquer um dos valores. */
export interface TransactionFilters {
  type?: TransactionType;
  q?: string;
  category?: string[]; // Filtro por NOME
  category_not?: string[];
  /** Texto vazio traz as transações sem conta. */
  account?: string[];
  payment?: PaymentMethod[];
  status?: "paid" | "planned";
  amount_min?: string;
  amount_max?: string;
  date_from?: string;
  date_to?: string;
  /** Id de uma transação: traz todas as parcelas da mesma compra. */
  series?: number;
}

export interface TransactionListQuery extends TransactionFilters {
  skip?: number;
  limit?: number;
  sort?: TransactionSort;
}

/** A parcela (ou repetição) dentro da compra, dívida ou renda a que pertence. */
export interface Installment {
  number: number;
  count: number;
  /** Quantas estão lançadas no app. Se forem menos que `count`, as somas são parciais. */
  launched: number;
  paid_count: number;
  total: string;
  paid: string;
  remaining: string;
  next_due: string | null;
  last_due: string;
}

export interface TransactionListItem extends TransactionRead {
  installment: Installment | null;
}

/** Resultado de uma ação em massa. Sem `undo_id`, nada mudou. */
export interface BulkResult {
  count: number;
  undo_id: number | null;
}

export type ExportFormat = "csv" | "ofx";

export interface TransactionListResult {
  items: TransactionListItem[];
  total: number;
  total_income: string;
  total_expense: string;
  /** Resultado de cada dia, contando o que ficou em outra página. */
  day_totals: Record<string, string>;
}

export interface TransactionPredictResult {
  category_id: number | null;
}

export interface TransactionBulkCreate {
  items: TransactionCreate[];
}