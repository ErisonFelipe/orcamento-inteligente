import { useSearchParams } from "react-router-dom"

import type { InvestmentAction } from "@/components/investments/investment-menu"
import { InvestmentRow } from "@/components/investments/investment-row"
import { Button } from "@/components/ui/button"
import { Pills } from "@/components/ui/pills"
import { formatCurrency, formatSigned } from "@/lib/format"
import { classOf, currentValue, SORT_OPTIONS, sortInvestments, type SortKey } from "@/lib/investments"
import type { InvestmentRead } from "@/types/investment"

type InvestmentsListProps = {
  assets: InvestmentRead[]
  closed: InvestmentRead[]
  onAction: (action: InvestmentAction, investment: InvestmentRead) => void
}

const VIEWS = [["class", "Por classe"], ["all", "Todos juntos"]] as const
const sum = (items: InvestmentRead[]) => items.reduce((total, item) => total + currentValue(item), 0)

export function InvestmentsList({ assets, closed, onAction }: InvestmentsListProps) {
  // Na URL, para a escolha continuar ao recarregar a página.
  const [params, setParams] = useSearchParams()
  const view = params.get("view") === "all" ? "all" : "class"
  const sort = SORT_OPTIONS.find(([key]) => key === params.get("sort"))?.[0] ?? "value"

  function setParam(name: string, value: string) {
    setParams((current) => {
      current.set(name, value)
      return current
    }, { replace: true })
  }

  const sorted = sortInvestments(assets, sort)
  const groups = new Map<string, InvestmentRead[]>()
  for (const item of sorted) {
    const name = view === "class" ? classOf(item) : ""
    groups.set(name, [...(groups.get(name) ?? []), item])
  }
  const total = sum(assets)
  const ordered = [...groups].sort(([, a], [, b]) => sum(b) - sum(a))

  return (
    <div className="space-y-5">
      {assets.length > 1 && (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Pills label="Agrupar" value={view} options={VIEWS} onChange={(value) => setParam("view", value)} />
          <label className="flex items-center gap-2 text-sm text-muted-foreground">
            Ordenar por
            <select
              value={sort} onChange={(e) => setParam("sort", e.target.value as SortKey)}
              className="h-9 rounded-md border border-input bg-background px-2 text-sm text-foreground outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              {SORT_OPTIONS.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
          </label>
        </div>
      )}

      {ordered.map(([name, items]) => (
        <section key={name} className="space-y-2">
          {name && (
            <div className="flex items-baseline justify-between gap-4">
              <h3 className="font-semibold">{name}</h3>
              <p className="text-sm text-muted-foreground">
                {formatCurrency(sum(items))}{total > 0 && ` · ${Math.round((sum(items) / total) * 100)}% do aplicado`}
              </p>
            </div>
          )}
          <ul className="space-y-2">
            {items.map((item) => <InvestmentRow key={item.id} investment={item} onAction={onAction} />)}
          </ul>
        </section>
      ))}

      {closed.length > 0 && (
        <details>
          <summary className="cursor-pointer text-sm font-medium text-muted-foreground">Encerrados ({closed.length})</summary>
          <ul className="mt-2 divide-y divide-border rounded-lg border">
            {closed.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center gap-3 px-4 py-2">
                <span className="min-w-0 flex-1 text-sm">{item.name}</span>
                <span className="text-sm text-muted-foreground">Resultado: {formatSigned(item.realized_profit)}</span>
                <Button variant="ghost" size="sm" onClick={() => onAction("history", item)}>Ver histórico</Button>
                <Button variant="ghost" size="sm" className="text-destructive" onClick={() => onAction("delete", item)}>Excluir</Button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
