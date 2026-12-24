import { formatCurrency } from "@/lib/format"
import type { BudgetItem } from "@/types/budget"

export function budgetMessage(item: BudgetItem): string {
  const limit = Number(item.monthly_limit)
  if (item.status === "exceeded") {
    return `Passou ${formatCurrency(Number(item.spent) - limit)} do limite.`
  }
  if (Number(item.projected) > limit) {
    return `Deve passar ${formatCurrency(Number(item.projected) - limit)} do limite até o fim do mês.`
  }
  return `Restam ${formatCurrency(limit - Number(item.spent))}.`
}
