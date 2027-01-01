import { TrendingDown, TrendingUp, Wallet } from "lucide-react"

import { formatCurrency, formatSigned } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { TransactionType } from "@/types/transaction"

type TransactionsSummaryProps = {
  income: number
  expense: number
  isFiltered: boolean
  type?: TransactionType
  onTypeChange: (type: TransactionType | undefined) => void
}

/** Quanto da renda sobrou, ou quanto os gastos passaram dela. Só faz sentido sem filtros. */
function savingsLabel(income: number, expense: number): string | null {
  if (income <= 0) return null
  const rate = Math.round(((income - expense) / income) * 100)
  return rate >= 0 ? `Taxa de poupança: ${rate}%` : `Gastos ${-rate}% acima da renda`
}

const CARD = "flex flex-col rounded-xl border border-border bg-card p-4 text-left sm:p-5"

export function TransactionsSummary({ income, expense, isFiltered, type, onTypeChange }: TransactionsSummaryProps) {
  const result = Math.round((income - expense) * 100) / 100
  const savings = isFiltered ? null : savingsLabel(income, expense)
  const tone = result > 0 ? "text-income" : result < 0 ? "text-expense" : "text-foreground"

  const cards = [
    { type: "income", title: "Receitas", value: formatSigned(income), icon: TrendingUp, tone: "text-income" },
    { type: "expense", title: "Despesas", value: formatSigned(-expense || 0), icon: TrendingDown, tone: "text-expense" },
  ] as const

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4">
      <div className={cn(CARD, "col-span-2 sm:col-span-1")}>
        <p className="flex items-center justify-between text-sm font-medium text-muted-foreground">
          Resultado <Wallet className={cn("size-4", tone)} />
        </p>
        <p className={cn("mt-2 font-heading text-2xl font-bold", tone)}>{formatCurrency(result)}</p>
        {savings ? (
          <p className={cn(
            "mt-1 w-fit rounded-full px-2 py-0.5 text-xs font-medium",
            result < 0 ? "bg-expense/10 text-expense" : "bg-income/10 text-emerald-700 dark:text-income",
          )}>
            {savings}
          </p>
        ) : (
          <p className="mt-1 text-xs text-muted-foreground">{isFiltered ? "Total filtrado" : "Receitas menos despesas"}</p>
        )}
      </div>

      {cards.map((card) => {
        const isOn = type === card.type
        return (
          <button
            key={card.type} type="button" aria-pressed={isOn}
            onClick={() => onTypeChange(isOn ? undefined : card.type)}
            className={cn(
              CARD, "outline-none transition-colors hover:border-primary/50 focus-visible:ring-3 focus-visible:ring-ring/50",
              isOn && "border-primary ring-1 ring-primary",
            )}
          >
            <span className="flex items-center justify-between text-sm font-medium text-muted-foreground">
              {card.title} <card.icon className={cn("size-4", card.tone)} />
            </span>
            <span className={cn("mt-2 font-heading text-lg font-bold sm:text-2xl", card.tone)}>{card.value}</span>
            <span className="mt-1 block text-xs text-muted-foreground">
              {isFiltered && "Total filtrado · "}{isOn ? "Clique para ver todas" : `Clique para ver só ${card.title.toLowerCase()}`}
            </span>
          </button>
        )
      })}
    </div>
  )
}
