import { formatDay, formatSigned, toIsoDate } from "@/lib/format"
import type { TransactionListItem } from "@/types/transaction"

import { TransactionItem } from "./transaction-item"

type TransactionsListProps = {
  items: TransactionListItem[]
  dayTotals: Record<string, string>
  /** Agrupa por dia. Só faz sentido com a lista em ordem de data. */
  byDay: boolean
  selected: Set<number>
  onSelect: (ids: number[], selected: boolean) => void
}

function groupByDay(items: TransactionListItem[]): [string, TransactionListItem[]][] {
  const days = new Map<string, TransactionListItem[]>()
  for (const item of items) days.set(item.date, [...(days.get(item.date) ?? []), item])
  return [...days]
}

export function TransactionsList({ items, dayTotals, byDay, selected, onSelect }: TransactionsListProps) {
  const today = toIsoDate()
  const showAccount = items.some((item) => item.account)

  const renderItems = (group: TransactionListItem[]) => (
    <ul className="divide-y divide-border">
      {group.map((transaction) => (
        <TransactionItem
          key={transaction.id} transaction={transaction} showDate={!byDay} showAccount={showAccount}
          isSelected={selected.has(transaction.id)} onSelect={(value) => onSelect([transaction.id], value)}
        />
      ))}
    </ul>
  )

  if (!byDay) return <div className="overflow-hidden rounded-lg border border-border bg-card">{renderItems(items)}</div>

  return (
    <div className="divide-y divide-border overflow-hidden rounded-lg border border-border bg-card">
      {groupByDay(items).map(([day, group]) => (
        <section key={day}>
          <h3 className="flex flex-wrap items-center justify-between gap-x-4 border-b border-border bg-secondary/60 px-3 py-2 text-sm sm:px-4">
            <span className="font-semibold">{formatDay(day)}{day === today && " (hoje)"}</span>
            <span className="font-sans text-muted-foreground">
              Total do dia: <span className="font-medium text-foreground">{formatSigned(dayTotals[day] ?? 0)}</span>
            </span>
          </h3>
          {renderItems(group)}
        </section>
      ))}
    </div>
  )
}
