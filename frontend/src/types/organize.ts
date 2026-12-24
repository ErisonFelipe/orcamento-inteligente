import type { TransactionType } from "@/types/transaction"

export interface UncategorizedGroup {
  title: string
  detail: string | null
  type: TransactionType
  count: number
  total: string
  transaction_ids: number[]
}

export interface OrganizeOverview {
  own_names: { name: string; transactions: number }[]
  groups: UncategorizedGroup[]
}
