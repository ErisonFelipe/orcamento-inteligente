import { useState } from "react"
import { Link } from "react-router-dom"

import { BudgetAlerts } from "@/components/budgets/budget-alerts"
import { CategoriesCard } from "@/components/home/categories-card"
import { ForecastSteps, MONTHS_NEEDED } from "@/components/home/forecast-steps"
import { MonthCard } from "@/components/home/month-card"
import { FutureCard, HistoryChart } from "@/components/home/months-charts"
import { DueCard, LatestCard, LimitsCard } from "@/components/home/now-cards"
import { TodayCards } from "@/components/home/today-cards"
import { MonthSelector } from "@/components/layout/month-selector"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useBalance } from "@/hooks/use-balance"
import { useDashboardSummary, useFinancialProjection } from "@/hooks/use-dashboard"
import { useOrganizeOverview } from "@/hooks/use-organize"
import { countUncategorized } from "@/lib/organize"
import type { OrganizeOverview } from "@/types/organize"

export function DashboardPage() {
  const today = new Date()
  const [month, setMonth] = useState(today.getMonth() + 1)
  const [year, setYear] = useState(today.getFullYear())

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
      <TodayCards balance={balance.data} />
      <PendingCard organize={organize.data} />

      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 pt-2">
        <h2 className="text-lg font-semibold">O mês</h2>
        <MonthSelector month={month} year={year} onChange={(m, y) => { setMonth(m); setYear(y) }} />
      </div>
      <BudgetAlerts month={month} year={year} />
      {summary.data ? (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          <MonthCard data={summary.data} month={month} year={year} />
          <CategoriesCard
            key={`${year}-${month}`} items={summary.data.expenses_by_category}
            spent={Number(summary.data.done.expense)} month={month} year={year}
          />
        </div>
      ) : <Skeleton className="h-64 w-full rounded-xl" />}

      <h2 className="pt-2 text-lg font-semibold">O caminho</h2>
      {projection.data.history_months >= MONTHS_NEEDED ? (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          <HistoryChart months={summary.data?.monthly_summary ?? []} />
          <FutureCard projection={projection.data} />
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <ForecastSteps
            completeMonths={projection.data.history_months} months={summary.data?.monthly_summary ?? []}
          />
          <DueCard />
          <LimitsCard />
          <LatestCard />
          <HistoryChart months={summary.data?.monthly_summary ?? []} className="lg:col-span-2" />
        </div>
      )}
    </div>
  )
}

/** O que ainda distorce os números desta tela. */
function PendingCard({ organize }: { organize: OrganizeOverview }) {
  const count = countUncategorized(organize)
  const needsName = organize.own_names.length === 0 && organize.groups.some((group) => group.detail?.includes("Pix"))
  if (count === 0 && !needsName) return null

  return (
    <Card className="border-primary/30 bg-primary/5">
      <CardContent className="flex flex-row flex-wrap items-center justify-between gap-4">
        <div className="min-w-0 flex-1 basis-64">
          <h2 className="font-semibold">Falta revisar</h2>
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
          Revisar
        </Link>
      </CardContent>
    </Card>
  )
}
