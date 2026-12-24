import { useState } from "react"
import { Link } from "react-router-dom"

import { BudgetAlerts } from "@/components/budgets/budget-alerts"
import { CashDialog } from "@/components/home/cash-dialog"
import { FutureCard, HistoryChart } from "@/components/home/months-charts"
import { MonthSelector } from "@/components/layout/month-selector"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useBalance } from "@/hooks/use-balance"
import { useDashboardSummary, useFinancialProjection } from "@/hooks/use-dashboard"
import { useOrganizeOverview } from "@/hooks/use-organize"
import { formatCurrency } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { BalanceSheet } from "@/types/balance"
import type { CategoryExpense, DashboardSummary, ProjectionResponse } from "@/types/dashboard"
import type { OrganizeOverview } from "@/types/organize"

const MAX_CATEGORIES = 6

const VERDICTS: Record<BalanceSheet["verdict"]["level"], string> = {
  unknown: "Ainda não dá para dizer",
  negative: "Não, você deve mais do que tem",
  starting: "Ainda não",
  building: "Ainda não, mas está construindo",
  comfortable: "Quase lá",
  rich: "Sim",
}

export function DashboardPage() {
  const today = new Date()
  const [month, setMonth] = useState(today.getMonth() + 1)
  const [year, setYear] = useState(today.getFullYear())
  const isCurrentMonth = month === today.getMonth() + 1 && year === today.getFullYear()

  const summary = useDashboardSummary(month, year)
  const projection = useFinancialProjection()
  const balance = useBalance()
  const organize = useOrganizeOverview()
  const queries = [summary, projection, balance, organize]

  if (queries.some((query) => query.isError)) {
    return (
      <div className="p-8 text-center text-destructive">
        <p>Erro ao carregar o resumo.</p>
        <Button variant="outline" className="mt-4" onClick={() => queries.forEach((query) => query.refetch())}>
          Tentar novamente
        </Button>
      </div>
    )
  }
  if (!projection.data || !balance.data || !organize.data) return <Skeleton className="h-96 w-full rounded-xl" />

  return (
    <div className="space-y-6">
      <TodayCard projection={projection.data} balance={balance.data} />
      <PendingCard organize={organize.data} />

      <div className="flex items-center justify-between gap-4 pt-2">
        <h2 className="text-lg font-semibold">O mês</h2>
        <MonthSelector month={month} year={year} onChange={(m, y) => { setMonth(m); setYear(y) }} />
      </div>
      <BudgetAlerts month={month} year={year} />
      {summary.data ? (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          <MonthCard data={summary.data} isCurrent={isCurrentMonth} />
          <CategoriesCard items={summary.data.expenses_by_category} />
        </div>
      ) : <Skeleton className="h-64 w-full rounded-xl" />}

      <h2 className="pt-2 text-lg font-semibold">O caminho</h2>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <HistoryChart months={summary.data?.monthly_summary ?? []} />
        <FutureCard projection={projection.data} />
      </div>
    </div>
  )
}

function TodayCard({ projection, balance }: { projection: ProjectionResponse; balance: BalanceSheet }) {
  const [isCorrecting, setIsCorrecting] = useState(false)
  const cash = Number(projection.current_balance)

  return (
    <Card>
      <CardContent className="grid gap-6 sm:grid-cols-3">
        <div>
          <p className="text-sm text-muted-foreground">Nas contas hoje</p>
          <p className={cn("text-3xl font-bold tracking-tight", cash < 0 && "text-expense")}>{formatCurrency(cash)}</p>
          <button
            type="button" className="text-sm font-medium text-primary hover:underline"
            onClick={() => setIsCorrecting(true)}
          >
            Não bate com o banco? Corrigir
          </button>
        </div>
        <div>
          <p className="text-sm text-muted-foreground">Patrimônio</p>
          <p className="text-3xl font-bold tracking-tight">{formatCurrency(balance.net_worth)}</p>
          <p className="text-sm text-muted-foreground">Tudo que você tem, menos o que deve</p>
        </div>
        <div>
          <p className="text-sm text-muted-foreground">Estou rico?</p>
          <p className="text-xl font-bold leading-9">{VERDICTS[balance.verdict.level]}</p>
          <Link to="/wealth" className="text-sm font-medium text-primary hover:underline">Ver por quê</Link>
        </div>
        {isCorrecting && <CashDialog onClose={() => setIsCorrecting(false)} />}
      </CardContent>
    </Card>
  )
}

/** O que ainda distorce os números desta tela. */
function PendingCard({ organize }: { organize: OrganizeOverview }) {
  const count = organize.groups.reduce((total, group) => total + group.count, 0)
  const needsName = organize.own_names.length === 0 && organize.groups.some((group) => group.detail?.includes("Pix"))
  if (count === 0 && !needsName) return null

  return (
    <Card className="border-primary/30 bg-primary/5">
      <CardContent className="flex flex-row flex-wrap items-center justify-between gap-4">
        <div className="min-w-0 flex-1 basis-64">
          <h2 className="font-semibold">Falta organizar</h2>
          <ul className="text-sm text-muted-foreground">
            {needsName && <li>Diga seu nome nos extratos, para Pix entre suas contas não contar como gasto.</li>}
            {count > 0 && (
              <li>{count === 1 ? "1 transação está" : `${count} transações estão`} sem categoria.</li>
            )}
          </ul>
        </div>
        <Link
          to="/organize"
          className="inline-flex h-9 items-center rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          Organizar
        </Link>
      </CardContent>
    </Card>
  )
}

function MonthCard({ data, isCurrent }: { data: DashboardSummary; isCurrent: boolean }) {
  const income = Number(data.month_income)
  const expense = Number(data.month_expense)
  const result = income - expense
  const remaining = Number(data.forecast?.projected_expense ?? 0) - Number(data.forecast?.current_expense ?? 0)

  return (
    <Card>
      <CardContent>
        <h3 className="mb-2 font-semibold">Entrou e saiu</h3>
        <dl className="text-sm">
          <Line label="Entrou" value={formatCurrency(income)} />
          <Line label="Saiu" value={formatCurrency(expense)} />
          <div className="mt-1 flex justify-between gap-4 border-t border-border pt-3 text-base font-semibold">
            <dt>{result >= 0 ? "Sobrou" : "Faltou"}</dt>
            <dd className={result >= 0 ? "text-income" : "text-expense"}>{formatCurrency(Math.abs(result))}</dd>
          </div>
        </dl>
        {isCurrent && remaining > 0 && (
          <p className="mt-3 text-sm text-muted-foreground">
            Pelo seu histórico, ainda devem sair cerca de {formatCurrency(remaining)} até o fim do mês.
          </p>
        )}
      </CardContent>
    </Card>
  )
}

function Line({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4 py-2">
      <dt>{label}</dt>
      <dd className="font-medium">{value}</dd>
    </div>
  )
}

function CategoriesCard({ items }: { items: CategoryExpense[] }) {
  const total = items.reduce((sum, item) => sum + Number(item.total), 0)
  const shown = items.slice(0, MAX_CATEGORIES).map((item) => ({ name: item.name, total: Number(item.total) }))
  const rest = items.slice(MAX_CATEGORIES).reduce((sum, item) => sum + Number(item.total), 0)
  if (rest > 0) shown.push({ name: "Outras", total: rest })
  const largest = Math.max(...shown.map((item) => item.total), 1)

  return (
    <Card>
      <CardContent>
        <h3 className="mb-3 font-semibold">Para onde foi o dinheiro</h3>
        {shown.length === 0 && <p className="text-sm text-muted-foreground">Nenhuma despesa neste mês.</p>}
        <ul className="space-y-3">
          {shown.map((item) => (
            <li key={item.name}>
              <div className="mb-1 flex justify-between gap-4 text-sm">
                <span className="min-w-0 truncate">{item.name}</span>
                <span className="shrink-0">
                  <span className="font-medium">{formatCurrency(item.total)}</span>
                  <span className="ml-2 inline-block w-9 text-right text-muted-foreground">
                    {Math.round((item.total / total) * 100)}%
                  </span>
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-muted">
                <div
                  className={cn("h-full rounded-full", item.name === "Sem categoria" ? "bg-muted-foreground/50" : "bg-primary")}
                  style={{ width: `${(item.total / largest) * 100}%` }}
                />
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
