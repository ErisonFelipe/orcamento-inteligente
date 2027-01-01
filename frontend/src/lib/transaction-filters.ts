/** Filtros da tela de Transações: leitura da URL, período e textos dos filtros ativos. */

import { formatCurrency, formatDate, toIsoDate } from "@/lib/format"
import type { PaymentMethod, TransactionFilters, TransactionSort, TransactionType } from "@/types/transaction"

export const PAYMENTS: Record<PaymentMethod, string> = {
  pix: "Pix", transfer: "Transferência", debit: "Débito", credit: "Crédito", boleto: "Boleto",
}

export const SORTS: Record<TransactionSort, string> = {
  date_desc: "Mais recentes", date_asc: "Mais antigas", amount_desc: "Maior valor", amount_asc: "Menor valor",
  category: "Categoria", description: "Descrição (A a Z)",
}

export const NO_ACCOUNT = "Sem conta"

/** Mudança nos parâmetros da URL: `undefined` ou lista vazia tiram o filtro. */
export type FilterChanges = Record<string, string | string[] | undefined>

const pad = (n: number) => String(n).padStart(2, "0")

export function monthRange(month: number, year: number) {
  const prefix = `${year}-${pad(month)}`
  return { date_from: `${prefix}-01`, date_to: `${prefix}-${pad(new Date(year, month, 0).getDate())}` }
}

export function lastDays(days: number) {
  const start = new Date()
  start.setDate(start.getDate() - days + 1)
  return { date_from: toIsoDate(start), date_to: toIsoDate() }
}

function oneOf<T extends string>(value: string | null, options: readonly T[]): T | undefined {
  return options.find((option) => option === value)
}

export function readSort(params: URLSearchParams): TransactionSort {
  return oneOf(params.get("sort"), Object.keys(SORTS) as TransactionSort[]) ?? "date_desc"
}

/** Sem período na URL, vale o mês atual. `period=all` mostra tudo. */
export function readFilters(params: URLSearchParams): TransactionFilters {
  const text = (key: string) => params.get(key) || undefined
  const list = (key: string) => (params.has(key) ? params.getAll(key) : undefined)
  const today = new Date()
  const hasPeriod = params.has("date_from") || params.has("date_to") || params.get("period") === "all"
  const range = hasPeriod
    ? { date_from: text("date_from"), date_to: text("date_to") }
    : monthRange(today.getMonth() + 1, today.getFullYear())
  return {
    type: oneOf<TransactionType>(params.get("type"), ["income", "expense"]),
    q: text("q"),
    category: list("category")?.filter(Boolean),
    category_not: list("category_not")?.filter(Boolean),
    account: list("account"),
    payment: list("payment")?.filter((value): value is PaymentMethod => value in PAYMENTS),
    status: oneOf(params.get("status"), ["paid", "planned"]),
    amount_min: text("amount_min"),
    amount_max: text("amount_max"),
    series: Number(params.get("series")) || undefined,
    ...range,
  }
}

/** O mês que o período cobre por inteiro, se for exatamente um. */
export function wholeMonth({ date_from, date_to }: TransactionFilters): { month: number; year: number } | null {
  if (!date_from || !date_to) return null
  const [year, month] = date_from.split("-").map(Number)
  const range = monthRange(month, year)
  return range.date_from === date_from && range.date_to === date_to ? { month, year } : null
}

export function periodLabel({ date_from, date_to }: TransactionFilters): string {
  if (date_from && date_to) return `${formatDate(date_from)} a ${formatDate(date_to)}`
  if (date_from) return `Desde ${formatDate(date_from)}`
  if (date_to) return `Tudo até ${formatDate(date_to)}`
  return "Todo o período"
}

export type ActiveFilter = { key: string; label: string; remove: FilterChanges }

/** Cada filtro ligado, com o que fazer para tirá-lo. O período não conta: ele sempre existe. */
export function activeFilters(filters: TransactionFilters): ActiveFilter[] {
  const active: ActiveFilter[] = []
  const add = (key: string, label: string, remove: FilterChanges) => active.push({ key, label, remove })
  const addList = (key: "category" | "category_not" | "account" | "payment", label: (value: string) => string) => {
    const values: string[] = filters[key] ?? []
    for (const value of values) {
      add(`${key}:${value}`, label(value), { [key]: values.filter((other) => other !== value) })
    }
  }
  if (filters.series) add("series", "Parcelas da mesma compra", { series: undefined, period: undefined })
  if (filters.q) add("q", `“${filters.q}”`, { q: undefined })
  if (filters.type) add("type", filters.type === "income" ? "Receitas" : "Despesas", { type: undefined })
  addList("category", (name) => name)
  addList("category_not", (name) => `Menos ${name}`)
  addList("account", (name) => name || NO_ACCOUNT)
  addList("payment", (method) => PAYMENTS[method as PaymentMethod])
  if (filters.status) add("status", filters.status === "paid" ? "Efetivadas" : "Previstas", { status: undefined })
  if (filters.amount_min) add("amount_min", `A partir de ${formatCurrency(filters.amount_min)}`, { amount_min: undefined })
  if (filters.amount_max) add("amount_max", `Até ${formatCurrency(filters.amount_max)}`, { amount_max: undefined })
  return active
}
