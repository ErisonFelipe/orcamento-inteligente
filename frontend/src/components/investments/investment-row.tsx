import { InvestmentMenu, type InvestmentAction } from "@/components/investments/investment-menu"
import { InvestmentStatus } from "@/components/investments/investment-status"
import { Button } from "@/components/ui/button"
import { formatCurrency, formatDate, formatSigned, toIsoDate } from "@/lib/format"
import { currentValue, describeQuantity, formatRate, kindOf, profitOf } from "@/lib/investments"
import { cn } from "@/lib/utils"
import type { InvestmentRead } from "@/types/investment"

type InvestmentRowProps = {
  investment: InvestmentRead
  onAction: (action: InvestmentAction, investment: InvestmentRead) => void
}

/** Taxa e vencimento na renda fixa; quantidade e preços nas ações e cotas. */
function detailsOf(inv: InvestmentRead): string[] {
  const quantity = Number(inv.quantity ?? 0)
  if (quantity > 0) {
    const current = inv.current_value === null ? [] : [`Atual ${formatCurrency(currentValue(inv) / quantity)}`]
    return [describeQuantity(inv, quantity), `PM ${formatCurrency(Number(inv.amount) / quantity)}`, ...current]
  }
  const details: string[] = []
  if (inv.rate) details.push(inv.rate)
  if (inv.liquidity) details.push(inv.liquidity === "daily" ? "Liquidez diária" : "Liquidez no vencimento")
  if (inv.maturity) details.push(`${inv.maturity < toIsoDate() ? "Venceu" : "Vence"} em ${formatDate(inv.maturity)}`)
  return details
}

const MISSING = { units: "Informar quantidade", fixed: "Informar taxa e vencimento", other: null }

export function InvestmentRow({ investment, onAction }: InvestmentRowProps) {
  const { profit, rate } = profitOf(investment)
  const realized = Number(investment.realized_profit)
  const details = detailsOf(investment)
  const missing = MISSING[kindOf(investment)]

  return (
    <li className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-lg border bg-card p-4">
      <div className="min-w-0 space-y-1">
        <p className="font-medium">{investment.name}</p>
        {details.length > 0 ? <p className="text-sm">{details.join(" · ")}</p> : missing && (
          <button type="button" className="text-sm font-medium text-primary hover:underline" onClick={() => onAction("edit", investment)}>
            {missing}
          </button>
        )}
        <InvestmentStatus investment={investment} />
      </div>

      <div className="ml-auto flex items-center gap-2">
        <div className="text-right">
          <p className="font-semibold tabular-nums text-primary">{formatCurrency(currentValue(investment))}</p>
          {investment.current_value === null ? <p className="text-xs text-muted-foreground">Valor ainda não atualizado</p> : (
            <p className={cn("text-xs tabular-nums", profit > 0 ? "text-income" : profit < 0 ? "text-expense" : "text-muted-foreground")}>
              {formatSigned(profit)}{rate !== null && ` · ${formatRate(rate)}`}
            </p>
          )}
          {realized !== 0 && <p className="text-xs text-muted-foreground">{formatSigned(realized)} já recebidos</p>}
        </div>
        <Button variant="outline" size="sm" className="ml-2" onClick={() => onAction("value", investment)}>Atualizar</Button>
        <InvestmentMenu investment={investment} onAction={onAction} />
      </div>
    </li>
  )
}
