import { useState } from "react"
import { ChevronDown, ChevronRight, ChevronUp } from "lucide-react"
import { Link } from "react-router-dom"

import { CategoryIcon } from "@/components/categories/category-icon"
import { Card, CardContent } from "@/components/ui/card"
import { formatCurrency } from "@/lib/format"
import type { CategoryExpense } from "@/types/dashboard"

const TOP = 3

type Row = { name: string; color: string; total: number; percent: number }

/** Percentuais inteiros que somam 100: as sobras vão para quem mais perdeu no arredondamento. */
function toRows(items: CategoryExpense[], total: number): Row[] {
  const rows = items.map((item) => {
    const exact = (Number(item.total) / total) * 100
    return { name: item.name, color: item.color, total: Number(item.total), percent: Math.floor(exact), lost: exact % 1 }
  })
  const missing = 100 - rows.reduce((sum, row) => sum + row.percent, 0)
  for (const row of [...rows].sort((a, b) => b.lost - a.lost).slice(0, missing)) row.percent += 1
  return rows
}

type CategoriesCardProps = { items: CategoryExpense[]; spent: number; month: number; year: number }

export function CategoriesCard({ items, spent, month, year }: CategoriesCardProps) {
  const [isExpanded, setIsExpanded] = useState(false)
  const total = items.reduce((sum, item) => sum + Number(item.total), 0)
  const rows = toRows(items, total)
  const rest = rows.slice(TOP)

  function transactionsPath(name: string) {
    const prefix = `${year}-${String(month).padStart(2, "0")}`
    const params = new URLSearchParams({
      type: "expense", category: name, date_from: `${prefix}-01`,
      date_to: `${prefix}-${new Date(year, month, 0).getDate()}`, page: "1",
    })
    return `/transactions?${params}`
  }

  return (
    <Card>
      <CardContent>
        <h3 className="font-semibold">Para onde foi o dinheiro</h3>
        {total - spent >= 0.01 && (
          <p className="text-sm text-muted-foreground">Inclui o que já está lançado para os próximos dias.</p>
        )}
        {rows.length === 0 && <p className="text-sm text-muted-foreground">Nenhuma despesa neste mês.</p>}
        <ul className="-mx-2 space-y-1">
          {(isExpanded ? rows : rows.slice(0, TOP)).map((row) => (
            <li key={row.name}>
              <Link
                to={transactionsPath(row.name)} title={`Ver as transações de ${row.name}`}
                className="flex items-center gap-3 rounded-lg p-2 hover:bg-accent/50"
              >
                <CategoryIcon name={row.name} color={row.color} className="size-9" />
                <RowContent {...row} />
                <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden />
              </Link>
            </li>
          ))}
          {rest.length > 0 && (
            <li>
              <button
                type="button" aria-expanded={isExpanded} onClick={() => setIsExpanded(!isExpanded)}
                className="flex w-full items-center gap-3 rounded-lg p-2 text-left hover:bg-accent/50"
              >
                {isExpanded ? (
                  <span className="flex-1 pl-12 text-sm font-medium text-primary">Mostrar menos</span>
                ) : (
                  <>
                    <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-bold text-muted-foreground">
                      +{rest.length}
                    </span>
                    <RowContent
                      name="Outras" color="var(--muted-foreground)"
                      total={rest.reduce((sum, row) => sum + row.total, 0)}
                      percent={rest.reduce((sum, row) => sum + row.percent, 0)}
                    />
                  </>
                )}
                {isExpanded
                  ? <ChevronUp className="size-4 shrink-0 text-muted-foreground" aria-hidden />
                  : <ChevronDown className="size-4 shrink-0 text-muted-foreground" aria-hidden />}
              </button>
            </li>
          )}
        </ul>
      </CardContent>
    </Card>
  )
}

function RowContent({ name, color, total, percent }: Row) {
  return (
    <span className="min-w-0 flex-1">
      <span className="mb-1 flex justify-between gap-4 text-sm">
        <span className="min-w-0 truncate">{name}</span>
        <span className="shrink-0">
          <span className="font-medium">{formatCurrency(total)}</span>
          <span className="ml-2 inline-block w-9 text-right text-muted-foreground">{percent}%</span>
        </span>
      </span>
      <span className="block h-2 overflow-hidden rounded-full bg-secondary">
        <span className="block h-full min-w-1 rounded-full" style={{ width: `${percent}%`, backgroundColor: color }} />
      </span>
    </span>
  )
}
