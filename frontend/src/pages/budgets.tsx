import { useState } from "react"
import { AlertTriangle, Target } from "lucide-react"
import { Link } from "react-router-dom"

import { BudgetLimitDialog } from "@/components/budgets/budget-limit-dialog"
import { MonthSelector } from "@/components/layout/month-selector"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useBudgets } from "@/hooks/use-budgets"
import { budgetMessage } from "@/lib/budget"
import { formatCurrency } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { BudgetItem } from "@/types/budget"

const BAR_COLOR: Record<BudgetItem["status"], string> = {
  no_limit: "bg-muted-foreground",
  ok: "bg-income",
  warning: "bg-amber-500",
  exceeded: "bg-destructive",
}

export function BudgetsPage() {
  const today = new Date()
  const [month, setMonth] = useState(today.getMonth() + 1)
  const [year, setYear] = useState(today.getFullYear())
  const [editing, setEditing] = useState<BudgetItem | null>(null)

  const { data, isLoading, isError, refetch } = useBudgets(month, year)

  const limited = data?.items.filter((item) => item.monthly_limit !== null) ?? []
  const unlimited = data?.items.filter((item) => item.monthly_limit === null) ?? []

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <MonthSelector month={month} year={year} onChange={(m, y) => { setMonth(m); setYear(y) }} />
      </div>

      {isLoading && (
        <div className="space-y-4">
          <Skeleton className="h-28 w-full rounded-xl" />
          <Skeleton className="h-48 w-full rounded-xl" />
        </div>
      )}

      {isError && (
        <div className="p-8 text-center text-destructive">
          <p>Erro ao carregar o orçamento. Verifique se o backend está rodando.</p>
          <Button variant="outline" onClick={() => refetch()} className="mt-4">Tentar novamente</Button>
        </div>
      )}

      {data && data.items.length === 0 && (
        <div className="flex flex-col items-center rounded-lg border border-dashed p-12 text-center">
          <Target className="mb-4 h-10 w-10 text-primary" />
          <h3 className="text-lg font-semibold">Nenhuma categoria</h3>
          <p className="mb-4 text-sm text-muted-foreground">O orçamento é definido por categoria.</p>
          <Link to="/categories" className="text-sm font-medium text-primary hover:underline">
            Criar categorias
          </Link>
        </div>
      )}

      {data && limited.length > 0 && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Total label="Limite total" value={data.total_limit} />
            <Total label="Gasto até agora" value={data.total_spent} />
            <Total
              label="Previsão do mês"
              value={data.total_projected}
              alert={Number(data.total_projected) > Number(data.total_limit)}
            />
          </div>

          <Card>
            <CardContent className="divide-y divide-border">
              {limited.map((item) => (
                <LimitedRow key={item.category_id} item={item} onEdit={() => setEditing(item)} />
              ))}
            </CardContent>
          </Card>
        </>
      )}

      {data && Number(data.uncategorized_spent) > 0 && (
        <p className="flex items-center gap-2 text-sm text-muted-foreground">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500" />
          {formatCurrency(data.uncategorized_spent)} em gastos sem categoria estão fora do orçamento.
        </p>
      )}

      {unlimited.length > 0 && (
        <div className="space-y-3">
          <div>
            <h2 className="text-lg font-semibold">Categorias sem limite</h2>
            <p className="text-sm text-muted-foreground">
              A sugestão corta 10% dos gastos variáveis e mantém as contas fixas.
            </p>
          </div>
          <Card>
            <CardContent className="divide-y divide-border">
              {unlimited.map((item) => (
                <div key={item.category_id} className="flex items-center justify-between gap-4 py-3 first:pt-0 last:pb-0">
                  <div className="min-w-0">
                    <CategoryName item={item} />
                    <p className="text-xs text-muted-foreground">
                      {formatCurrency(item.spent)} gastos no mês
                      {item.average !== null && `, média de ${formatCurrency(item.average)}`}
                    </p>
                  </div>
                  <Button variant="outline" size="sm" onClick={() => setEditing(item)}>
                    Definir limite
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      {editing && <BudgetLimitDialog item={editing} onClose={() => setEditing(null)} />}
    </div>
  )
}

function Total({ label, value, alert = false }: { label: string; value: string; alert?: boolean }) {
  return (
    <Card>
      <CardContent>
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className={cn("text-2xl font-bold", alert && "text-destructive")}>{formatCurrency(value)}</p>
      </CardContent>
    </Card>
  )
}

function CategoryName({ item }: { item: BudgetItem }) {
  return (
    <span className="flex items-center gap-2 font-medium">
      <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: item.category_color }} />
      <span className="truncate">{item.category_name}</span>
    </span>
  )
}

function LimitedRow({ item, onEdit }: { item: BudgetItem; onEdit: () => void }) {
  const limit = Number(item.monthly_limit)
  const percent = Math.round((Number(item.spent) / limit) * 100)

  return (
    <div className="space-y-2 py-4 first:pt-0 last:pb-0">
      <div className="flex items-center justify-between gap-4">
        <CategoryName item={item} />
        <Button variant="ghost" size="sm" onClick={onEdit}>Editar</Button>
      </div>
      <div
        className="h-2 w-full overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-label={`Gasto em ${item.category_name}`}
        aria-valuenow={Math.min(percent, 100)}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className={cn("h-full rounded-full", BAR_COLOR[item.status])}
          style={{ width: `${Math.min(percent, 100)}%` }}
        />
      </div>
      <div className="flex flex-wrap justify-between gap-x-4 text-sm">
        <span className="text-muted-foreground">
          {formatCurrency(item.spent)} de {formatCurrency(limit)} ({percent}%)
        </span>
        <span className={cn(
          item.status === "exceeded" && "font-medium text-destructive",
          item.status === "warning" && "font-medium text-amber-600 dark:text-amber-400",
          item.status === "ok" && "text-muted-foreground",
        )}>
          {budgetMessage(item)}
        </span>
      </div>
    </div>
  )
}
