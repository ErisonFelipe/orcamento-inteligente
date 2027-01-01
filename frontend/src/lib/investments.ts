import type { InvestmentRead } from "@/types/investment"

export const CASH_NAME = "Caixa (Não alocado)"

/** De onde veio o dinheiro: já saiu da conta, ainda vai sair ou já era investimento antes do app. */
export type Origin = "debited" | "pending" | "owned"

export const ORIGIN_OPTIONS: { value: Origin; label: string; hint: string }[] = [
  { value: "debited", label: "Já saiu da minha conta", hint: "Desconta do saldo em conta agora." },
  { value: "pending", label: "Ainda vai sair da minha conta", hint: "Fica aguardando até você dar baixa." },
  { value: "owned", label: "Eu já tinha antes de usar o app", hint: "Não mexe no saldo em conta." },
]

export const isCash = (inv: InvestmentRead) => inv.name === CASH_NAME || inv.type === "Caixa"

export const currentValue = (inv: InvestmentRead) => Number(inv.current_value ?? inv.amount)

export function originOf(inv: InvestmentRead): Origin {
  if (Number(inv.pending_debit) > 0) return "pending"
  return Number(inv.from_account) > 0 ? "debited" : "owned"
}

/** O que saiu e o que vai sair da conta depois de editar o valor ou a origem de um aporte. */
export function movedFromAccount(original: InvestmentRead, amount: number, origin: Origin) {
  const debited = Number(original.from_account)
  const total = debited + Number(original.pending_debit)
  // Mudar o valor do aporte muda na mesma medida o que sai da conta. O resto já
  // estava investido e continua fora do saldo.
  const moved = total > 0 ? Math.max(0, total + amount - Number(original.amount))
    : Math.max(0, amount - Number(original.amount) + Number(original.opening_amount))

  let fromAccount = 0
  if (origin === "debited") fromAccount = moved
  else if (origin === "pending" && originOf(original) === "pending") fromAccount = Math.min(debited, moved)
  return {
    from_account: fromAccount.toFixed(2),
    pending_debit: (origin === "pending" ? moved - fromAccount : 0).toFixed(2),
  }
}

const cents = (value: number) => Math.round(value * 100) / 100

/** Já resgatado por inteiro: fica só pelo histórico. */
export const isClosed = (inv: InvestmentRead) => Number(inv.amount) === 0 && currentValue(inv) === 0

/** Quanto o que ainda está investido vale a mais, ou a menos, do que custou. */
export function profitOf(inv: InvestmentRead) {
  const cost = Number(inv.amount)
  const profit = cents(currentValue(inv) - cost)
  return { profit, rate: cost > 0 ? profit / cost : null }
}

/** Separa o que foi aportado do que rendeu, incluindo vendas e proventos já recebidos. */
export function summarize(items: InvestmentRead[]) {
  const assets = items.filter((item) => !isCash(item) && !isClosed(item))
  const add = (list: InvestmentRead[], read: (item: InvestmentRead) => number) =>
    cents(list.reduce((sum, item) => sum + read(item), 0))

  const applied = add(assets, currentValue)
  const cash = add(items.filter(isCash), currentValue)
  const total = cents(applied + cash)
  const cost = add(items, (item) => Number(item.amount))
  const openProfit = cents(total - cost)
  const realized = add(items, (item) => Number(item.realized_profit))
  const profit = cents(openProfit + realized)
  const everInvested = cost + add(items, (item) => Number(item.sold_cost))
  return {
    applied, cash, total, cost, openProfit, realized, profit,
    openRate: cost > 0 ? openProfit / cost : null,
    profitRate: everInvested > 0 ? profit / everInvested : null,
    assetCount: assets.length,
    /** Ativos que ainda valem o que custaram, porque o valor atual nunca foi informado. */
    outdated: assets.filter((item) => item.current_value === null).length,
  }
}

const rateFormatter = new Intl.NumberFormat("pt-BR", {
  style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1, signDisplay: "exceptZero",
})
const quantityFormatter = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 8 })

export const formatRate = (rate: number) => rateFormatter.format(rate)
export const formatQuantity = (quantity: number | string) => quantityFormatter.format(Number(quantity))

// ============================================================
// Classes: o tipo é texto livre, então a classe vem do que está escrito nele.
// ============================================================

export const TYPE_SUGGESTIONS = ["Ações", "CDB", "Renda Fixa", "Tesouro Direto", "LCI/LCA", "FII", "ETF", "Fundo", "Criptomoeda"]

/** "units" tem quantidade e preço; "fixed" tem taxa e vencimento. */
export type InvestmentKind = "units" | "fixed" | "other"

const plain = (text: string) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
const FIXED = /renda fixa|cdb|rdb|\blc[ia]?\b|\bcr[ia]\b|tesouro|debenture|poupanca/
const UNITS = /\bacoes\b|\bacao\b|\bfiis?\b|\betfs?\b|\bbdrs?\b|cripto|imobiliario/

export function kindOf({ type, name }: { type: string; name: string }): InvestmentKind {
  if (UNITS.test(plain(type))) return "units"
  return FIXED.test(plain(type)) || FIXED.test(plain(name)) ? "fixed" : "other"
}

export function classOf(inv: InvestmentRead): string {
  const type = plain(inv.type)
  if (kindOf(inv) === "fixed") return "Renda Fixa"
  if (/\bacoes\b|\bacao\b/.test(type)) return "Ações"
  if (/\bfiis?\b|imobiliario/.test(type)) return "FIIs"
  return inv.type
}

/** "1 ação", "10 cotas", "0,5 unidade". */
export function describeQuantity(inv: InvestmentRead, quantity: number | string) {
  const isOne = Number(quantity) <= 1
  const names = { "Ações": ["ação", "ações"], "FIIs": ["cota", "cotas"] }[classOf(inv)]
    ?? (/etf/.test(plain(inv.type)) ? ["cota", "cotas"] : ["unidade", "unidades"])
  return `${formatQuantity(quantity)} ${names[isOne ? 0 : 1]}`
}

export type SortKey = "value" | "profit" | "date" | "name"

export const SORT_OPTIONS: readonly (readonly [SortKey, string])[] = [
  ["value", "Maior valor"], ["profit", "Maior rentabilidade"], ["date", "Mais recentes"], ["name", "Nome"],
]

export function sortInvestments(items: InvestmentRead[], key: SortKey) {
  const compare: Record<SortKey, (a: InvestmentRead, b: InvestmentRead) => number> = {
    value: (a, b) => currentValue(b) - currentValue(a),
    profit: (a, b) => (profitOf(b).rate ?? 0) - (profitOf(a).rate ?? 0),
    date: (a, b) => b.date.localeCompare(a.date),
    name: (a, b) => a.name.localeCompare(b.name, "pt-BR"),
  }
  return [...items].sort((a, b) => compare[key](a, b) || a.name.localeCompare(b.name, "pt-BR"))
}
