import type { ReactNode } from "react"
import { Link } from "react-router-dom"

import { CategoryIcon } from "@/components/categories/category-icon"
import { Card, CardContent } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useBudgets } from "@/hooks/use-budgets"
import { useTransactions } from "@/hooks/use-transactions"
import { formatCurrency, formatDate, formatTransactionAmount, toIsoDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { TransactionRead } from "@/types/transaction"

const MAX_ROWS = 4
const DUE_DAYS = 7

type NowCardProps = {
  title: string
  link: { to: string; label: string }
  query: { isPending: boolean; isError: boolean }
  children: ReactNode
}

function NowCard({ title, link, query, children }: NowCardProps) {
  return (
    <Card>
      <CardContent>
        <div className="flex items-baseline justify-between gap-4">
          <h3 className="font-semibold">{title}</h3>
          <Link to={link.to} className="shrink-0 text-sm font-medium text-primary hover:underline">{link.label}</Link>
        </div>
        {query.isPending && <Skeleton className="h-24 w-full" />}
        {query.isError && <p className="text-sm text-destructive">Não deu para carregar. Recarregue a página.</p>}
        {!query.isPending && !query.isError && children}
      </CardContent>
    </Card>
  )
}

const emptyClass = "text-sm text-muted-foreground"

function TransactionRow({ item, date, amount }: { item: TransactionRead; date: string; amount: string }) {
  const { name, color } = item.category ?? { name: "Sem categoria", color: "#94a3b8" }
  return (
    <li className="flex items-center gap-3">
      <CategoryIcon name={name} color={color} className="size-9" />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium">{item.title}</p>
        <p className="truncate text-xs text-muted-foreground">{date} · {name}</p>
      </div>
      <span className="shrink-0 text-sm font-medium">{amount}</span>
    </li>
  )
}

/** Despesas lançadas de amanhã até daqui a uma semana. As de hoje o app já conta como pagas. */
export function DueCard() {
  const now = new Date()
  const tomorrow = toIsoDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1))
  const until = toIsoDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + DUE_DAYS))
  const query = useTransactions({ type: "expense", date_from: tomorrow, date_to: until, limit: 200 })

  const items = (query.data?.items ?? []).filter((item) => !item.own_transfer).reverse()
  const hidden = items.length - MAX_ROWS
  const dayName = (date: string) => (date === tomorrow ? "Amanhã" : formatDate(date))

  return (
    <NowCard
      title="Contas dos próximos 7 dias" query={query}
      link={{ to: `/transactions?type=expense&date_from=${tomorrow}&date_to=${until}&page=1`, label: "Ver todas" }}
    >
      {items.length === 0 ? (
        <p className={emptyClass}>Nenhuma conta lançada para vencer até {formatDate(until)}.</p>
      ) : (
        <>
          <p className="text-sm text-muted-foreground">
            {items.length === 1 ? "1 conta soma" : `${items.length} contas somam`}{" "}
            <strong className="text-foreground">{formatCurrency(query.data?.total_expense ?? 0)}</strong>
          </p>
          <ul className="space-y-3">
            {items.slice(0, MAX_ROWS).map((item) => (
              <TransactionRow key={item.id} item={item} date={dayName(item.date)} amount={formatCurrency(item.amount)} />
            ))}
          </ul>
          {hidden > 0 && <p className={emptyClass}>{hidden === 1 ? "E mais 1 conta." : `E mais ${hidden} contas.`}</p>}
        </>
      )}
    </NowCard>
  )
}

/** Quanto do limite de cada categoria já foi gasto neste mês. */
export function LimitsCard() {
  const now = new Date()
  const query = useBudgets(now.getMonth() + 1, now.getFullYear())
  const limits = (query.data?.items ?? [])
    .filter((item) => item.monthly_limit !== null)
    .map((item) => ({ ...item, percent: Math.round((Number(item.spent) / Number(item.monthly_limit)) * 100) }))
    .sort((a, b) => b.percent - a.percent)

  return (
    <NowCard
      title="Limites deste mês" query={query}
      link={{ to: "/budgets", label: limits.length === 0 ? "Definir limites" : "Ver orçamento" }}
    >
      {limits.length === 0 ? (
        <p className={emptyClass}>
          Nenhuma categoria tem limite. Defina quanto quer gastar em cada uma e acompanhe por aqui.
        </p>
      ) : (
        <ul className="space-y-3">
          {limits.slice(0, MAX_ROWS).map((item) => (
            <li key={item.category_id} className="flex items-center gap-3">
              <CategoryIcon name={item.category_name} color={item.category_color} className="size-9" />
              <div className="min-w-0 flex-1">
                <div className="mb-1 flex justify-between gap-4 text-sm">
                  <span className="min-w-0 truncate">{item.category_name}</span>
                  <span className={cn("shrink-0 font-medium", item.percent > 100 && "text-expense")}>
                    {item.percent}% do limite
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-secondary">
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${Math.min(item.percent, 100)}%`, backgroundColor: item.category_color }}
                  />
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {formatCurrency(item.spent)} de {formatCurrency(item.monthly_limit ?? 0)}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </NowCard>
  )
}

/** As últimas que já aconteceram, para uma conferência rápida. */
export function LatestCard() {
  const query = useTransactions({ date_to: toIsoDate(), limit: 3 })
  const items = query.data?.items ?? []

  return (
    <NowCard title="Últimas transações" query={query} link={{ to: "/transactions", label: "Ver todas" }}>
      {items.length === 0 ? <p className={emptyClass}>Nenhuma transação até hoje.</p> : (
        <ul className="space-y-3">
          {items.map((item) => (
            <TransactionRow
              key={item.id} item={item} date={formatDate(item.date)}
              amount={formatTransactionAmount(item.amount, item.type)}
            />
          ))}
        </ul>
      )}
    </NowCard>
  )
}
