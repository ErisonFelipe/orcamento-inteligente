import type { TransactionType } from "@/types/transaction"

export type StatementNote = "already_imported" | "possible_duplicate" | "card_payment"

export interface ImportItem {
  external_id: string
  description: string
  amount: string
  type: TransactionType
  date: string
  category_id: number | null
}

export interface StatementItem extends ImportItem {
  note: StatementNote | null
  selected: boolean
}

export interface StatementPreview {
  is_credit_card: boolean
  items: StatementItem[]
}

export interface ImportResult {
  created: number
  skipped: number
}
