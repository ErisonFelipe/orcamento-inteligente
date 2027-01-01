import { ArrowDownRight, ArrowLeftRight, ArrowUpRight, ChevronDown, Pencil } from "lucide-react"
import { useState } from "react"

import { DeleteTransactionButton } from "@/components/transactions/delete-transaction-button"
import { TransactionDetails } from "@/components/transactions/transaction-details"
import { Button } from "@/components/ui/button"
import { useTransactionDialog } from "@/contexts/transaction-dialog-context"
import { formatCurrency, formatDate, formatTransactionAmount, toIsoDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { TransactionListItem } from "@/types/transaction"

type TransactionItemProps = {
  transaction: TransactionListItem
  isSelected: boolean
  onSelect: (selected: boolean) => void
  /** Fora do agrupamento por dia, a data aparece na linha. */
  showDate: boolean
  showAccount: boolean
}

function installmentText({ installment, type }: TransactionListItem): string | null {
  if (!installment) return null
  const { number, count, remaining } = installment
  if (type === "income") return `Repetição ${number} de ${count}`
  return `Parcela ${number} de ${count} · ${Number(remaining) > 0 ? `Restam ${formatCurrency(remaining)}` : "Tudo pago"}`
}

export function TransactionItem({ transaction, isSelected, onSelect, showDate, showAccount }: TransactionItemProps) {
  const [isOpen, setIsOpen] = useState(false)
  const { openEdit } = useTransactionDialog()
  const isIncome = transaction.type === "income"
  const isOwn = transaction.own_transfer
  const Icon = isOwn ? ArrowLeftRight : isIncome ? ArrowUpRight : ArrowDownRight
  const tone = isOwn ? "text-muted-foreground" : isIncome ? "text-income" : "text-expense"
  const title = transaction.installment ? transaction.title.replace(/\s*\(\d+\/\d+\)\s*$/, "") : transaction.title
  const category = transaction.category ?? { name: "Sem categoria", color: "#94a3b8" }

  return (
    <li className={cn("group", isSelected && "bg-primary/5")}>
      <div className="flex items-center gap-3 px-3 py-3 transition-colors hover:bg-accent/40 sm:px-4">
        <input
          type="checkbox" className="size-4 shrink-0 accent-primary" checked={isSelected}
          onChange={(e) => onSelect(e.target.checked)} aria-label={`Selecionar ${title}`}
        />
        <button
          type="button" aria-expanded={isOpen} onClick={() => setIsOpen(!isOpen)}
          className="flex min-w-0 flex-1 items-center gap-3 rounded-md text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
        >
          <span className={cn(
            "hidden size-9 shrink-0 items-center justify-center rounded-full sm:flex",
            tone, isOwn ? "bg-muted" : isIncome ? "bg-income/10" : "bg-expense/10",
          )}>
            <Icon className="size-4" />
          </span>
          <span className="min-w-0 flex-1">
            <span className="flex items-center gap-2">
              <span className="truncate font-heading font-medium" title={transaction.description}>{title}</span>
              {transaction.date > toIsoDate() && (
                <span className="shrink-0 rounded-full border border-dashed border-muted-foreground/60 px-1.5 text-xs text-muted-foreground">
                  Previsto
                </span>
              )}
              <ChevronDown className={cn("size-3.5 shrink-0 text-muted-foreground transition-transform", isOpen && "rotate-180")} aria-hidden />
            </span>
            <span className="mt-0.5 flex flex-wrap items-center gap-x-1.5 text-xs text-muted-foreground">
              {isOwn ? "Entre suas contas" : (
                <span className="inline-flex items-center gap-1.5">
                  <span className="size-2 shrink-0 rounded-full" style={{ backgroundColor: category.color }} aria-hidden />
                  {category.name}
                </span>
              )}
              {showDate && <span className="md:hidden">· {formatDate(transaction.date)}</span>}
              {transaction.account && <span className="lg:hidden">· {transaction.account}</span>}
              {[transaction.detail, installmentText(transaction)].filter(Boolean).map((text) => <span key={text}>· {text}</span>)}
            </span>
          </span>
        </button>

        {showDate && (
          <span className="hidden w-28 shrink-0 text-sm text-muted-foreground md:block">{formatDate(transaction.date)}</span>
        )}
        {showAccount && (
          <span className="hidden w-36 shrink-0 truncate text-sm text-muted-foreground lg:block" title={transaction.account ?? undefined}>
            {transaction.account ?? "—"}
          </span>
        )}
        <span className={cn("shrink-0 text-right font-heading font-semibold tabular-nums sm:w-32", tone)}>
          {formatTransactionAmount(transaction.amount, transaction.type)}
        </span>
        {/* No celular, as ações ficam dentro da linha aberta. */}
        <span className="hidden shrink-0 gap-1 transition-opacity group-focus-within:opacity-100 group-hover:opacity-100 md:flex [@media(hover:hover)]:opacity-0">
          <Button
            variant="ghost" size="icon-sm" className="text-muted-foreground" onClick={() => openEdit(transaction)}
            aria-label={`Editar ${title}`} title="Editar"
          >
            <Pencil />
          </Button>
          <DeleteTransactionButton transaction={transaction} />
        </span>
      </div>
      {isOpen && <TransactionDetails transaction={transaction} />}
    </li>
  )
}
