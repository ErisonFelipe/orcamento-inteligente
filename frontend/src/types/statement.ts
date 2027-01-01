import type { TransactionType } from "@/types/transaction"

export type StatementNote = "already_imported" | "possible_duplicate" | "own_transfer" | "card_payment" | "investment" | "unclear_sign"

export interface ImportItem {
  external_id: string
  account_id: string
  description: string
  amount: string
  type: TransactionType
  date: string
  category_id: number | null
  /** Nome da conta, gravado na transação. */
  account?: string | null
}

export interface StatementItem extends ImportItem {
  note: StatementNote | null
  selected: boolean
}

/** Saldo que a conta tinha antes do primeiro lançamento importado. */
export interface Opening {
  account_id: string
  label: string
  amount: string
  date: string
}

export interface StatementAccount {
  id: string
  label: string
  is_credit_card: boolean
  /** Se a soma dos lançamentos chega ao saldo do banco. null: sem como conferir. */
  matches_balance: boolean | null
  opening: { amount: string | null; date: string; selected: boolean } | null
}

export interface StatementPreview {
  accounts: StatementAccount[]
  items: StatementItem[]
}

export interface ImportResult {
  created: number
  skipped: number
}
