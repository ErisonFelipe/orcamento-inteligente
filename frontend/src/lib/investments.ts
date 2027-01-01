import type { InvestmentRead } from "@/types/investment"

export const CASH_NAME = "Caixa (Não alocado)"

/** De onde veio o dinheiro: já saiu da conta, ainda vai sair ou já era investimento antes do app. */
export type Origin = "debited" | "pending" | "owned"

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
  const moved = total > 0 ? Math.max(0, total + amount - Number(original.amount)) : amount

  let fromAccount = 0
  if (origin === "debited") fromAccount = moved
  else if (origin === "pending" && originOf(original) === "pending") fromAccount = Math.min(debited, moved)
  return {
    from_account: fromAccount.toFixed(2),
    pending_debit: (origin === "pending" ? moved - fromAccount : 0).toFixed(2),
  }
}
