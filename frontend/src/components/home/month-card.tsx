import type { ReactNode } from "react"
import { ArrowDown, ArrowUp } from "lucide-react"

import { Card, CardContent } from "@/components/ui/card"
import { formatCurrency } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { DashboardSummary } from "@/types/dashboard"

const MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

/** O que entrou e saiu no mês, separando o que já aconteceu do que ainda é previsão. */
export function MonthCard({ data, month, year }: { data: DashboardSummary; month: number; year: number }) {
  const today = new Date()
  const offset = (year - today.getFullYear()) * 12 + month - 1 - today.getMonth()
  const isCurrent = offset === 0

  const done = { income: Number(data.done.income), expense: Number(data.done.expense) }
  const left = { income: Number(data.left.income), expense: Number(data.left.expense) }
  const hasLeft = left.income > 0 || left.expense > 0
  const income = done.income + left.income
  const expense = done.expense + left.expense

  const lastDay = new Date(year, month, 0).getDate()
  const isPartial = isCurrent && today.getDate() < lastDay
  const previousName = MONTHS[(month + 10) % 12]
  const hasBadge = data.previous !== null && (
    change(done.income, data.previous.income) !== null || change(done.expense, data.previous.expense) !== null
  )

  return (
    <Card>
      <CardContent>
        <h3 className="font-semibold">Entrou e saiu</h3>
        {income + expense === 0 && <p className="text-sm text-muted-foreground">Nada lançado neste mês.</p>}
        {income + expense > 0 && <FlowBar income={income} expense={expense} period={offset > 0 ? "future" : hasLeft ? "current" : "past"} />}

        {offset <= 0 && (
          <Section title={hasLeft ? "Já aconteceu" : undefined}>
            <Line label="Entrou" value={done.income}>
              <ChangeBadge current={done.income} previous={data.previous?.income} month={previousName} upIsGood />
            </Line>
            <Line label="Saiu" value={done.expense}>
              <ChangeBadge current={done.expense} previous={data.previous?.expense} month={previousName} />
            </Line>
            <Result value={done.income - done.expense} positive="Sobrou" negative="Faltou" />
          </Section>
        )}
        {hasBadge && isPartial && (
          <p className="text-xs text-muted-foreground">
            Comparação com {previousName} até o dia {today.getDate()}.
          </p>
        )}

        {hasLeft && (
          <Section title={isCurrent ? "Ainda vai acontecer" : "Lançado para este mês"}>
            <Line label="Deve entrar" value={left.income} />
            <Line label="Deve sair" value={left.expense} />
            <Result value={income - expense} positive="Sobra prevista" negative="Falta prevista" />
          </Section>
        )}
        {hasLeft && isCurrent && (
          <p className="text-xs text-muted-foreground">
            A previsão soma o que já está lançado e o que costuma se repetir todo mês.
          </p>
        )}
      </CardContent>
    </Card>
  )
}

/** Proporção entre o que entra e o que sai no mês inteiro. */
function FlowBar({ income, expense, period }: { income: number; expense: number; period: "past" | "current" | "future" }) {
  const ratio = income > 0 ? Math.round((expense / income) * 100) : null
  const text = {
    past: ratio === null ? "Nada entrou neste mês." : `Saiu ${ratio}% do que entrou.`,
    current: ratio === null ? "Nada deve entrar neste mês." : `No mês todo, deve sair ${ratio}% do que entra.`,
    future: ratio === null ? "Nenhuma receita lançada." : `Do que está lançado, sai ${ratio}% do que entra.`,
  }[period]

  return (
    <div className="space-y-1.5">
      <div className="flex h-3 gap-0.5" aria-hidden>
        {income > 0 && (
          <div className="min-w-1 rounded-sm bg-income" style={{ flexGrow: income }} title={`Entra: ${formatCurrency(income)}`} />
        )}
        {expense > 0 && (
          <div className="min-w-1 rounded-sm bg-muted-foreground" style={{ flexGrow: expense }} title={`Sai: ${formatCurrency(expense)}`} />
        )}
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-income" />Entra</span>
        <span className="flex items-center gap-1.5"><span className="size-2 rounded-full bg-muted-foreground" />Sai</span>
        <span>{text}</span>
      </div>
    </div>
  )
}

function Section({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section>
      {title && <h4 className="text-xs font-semibold text-muted-foreground">{title}</h4>}
      <dl className="text-sm">{children}</dl>
    </section>
  )
}

function Line({ label, value, children }: { label: string; value: number; children?: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 py-1.5">
      <dt>{label}</dt>
      <dd className="flex flex-wrap items-center justify-end gap-x-2 font-medium">
        {children}
        {formatCurrency(value)}
      </dd>
    </div>
  )
}

function Result({ value, positive, negative }: { value: number; positive: string; negative: string }) {
  return (
    <div className="mt-1 flex justify-between gap-4 border-t border-border pt-2 text-base font-semibold">
      <dt>{value >= 0 ? positive : negative}</dt>
      <dd className={cn("shrink-0", value >= 0 ? "text-income" : "text-expense")}>{formatCurrency(Math.abs(value))}</dd>
    </div>
  )
}

/** Variação em %, ou null quando um dos lados é zero e a conta não diz nada. */
function change(current: number, previousText: string | undefined): number | null {
  const previous = Number(previousText ?? 0)
  if (current <= 0 || previous <= 0) return null
  return Math.round((current / previous - 1) * 100)
}

type ChangeBadgeProps = { current: number; previous?: string; month: string; upIsGood?: boolean }

function ChangeBadge({ current, previous, month, upIsGood = false }: ChangeBadgeProps) {
  const percent = change(current, previous)
  if (percent === null) return null
  if (percent === 0) {
    return <span className="rounded-full bg-secondary px-2 py-0.5 text-xs text-muted-foreground">igual a {month}</span>
  }

  const isUp = percent > 0
  const isGood = isUp === upIsGood
  const Arrow = isUp ? ArrowUp : ArrowDown
  return (
    <span
      className={cn(
        "inline-flex items-center gap-0.5 rounded-full px-2 py-0.5 text-xs",
        isGood
          ? "bg-income/10 text-emerald-700 dark:text-emerald-300"
          : "bg-expense/10 text-rose-700 dark:text-rose-300",
      )}
    >
      <Arrow className="size-3" aria-label={isUp ? "Subiu" : "Caiu"} />
      {Math.abs(percent)}% vs. {month}
    </span>
  )
}
