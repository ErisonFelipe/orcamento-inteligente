import { Wallet } from "lucide-react"
import type { ReactNode } from "react"

import { InvestmentStatus } from "@/components/investments/investment-status"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { formatCurrency } from "@/lib/format"
import { currentValue } from "@/lib/investments"
import type { InvestmentRead } from "@/types/investment"

type InvestmentsSummaryProps = {
  assets: InvestmentRead[]
  cashItems: InvestmentRead[]
  onInvest: () => void
  actionsFor: (investment: InvestmentRead) => ReactNode
}

const sum = (items: InvestmentRead[]) => items.reduce((total, item) => total + currentValue(item), 0)

/** O total e o que o compõe. O caixa só aparece aqui, não na lista de ativos. */
export function InvestmentsSummary({ assets, cashItems, onInvest, actionsFor }: InvestmentsSummaryProps) {
  const applied = sum(assets)
  const cash = sum(cashItems)

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <CardContent className="gap-1">
          <p className="text-sm font-medium text-muted-foreground">Total em Investimentos</p>
          <p className="mt-2 text-2xl font-bold text-primary">{formatCurrency(applied + cash)}</p>
          <p className="mt-1 text-sm text-muted-foreground">
            {cash > 0
              ? <>Sendo <strong>{formatCurrency(applied)}</strong> aplicados + <strong>{formatCurrency(cash)}</strong> em caixa</>
              : "Tudo aplicado, nada parado em caixa"}
          </p>
        </CardContent>
      </Card>

      {cashItems.length > 0 && (
        <Card className="border-primary/20 bg-primary/5">
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between gap-3">
              <p className="flex items-center gap-2 font-medium">
                <Wallet className="size-4 shrink-0 text-primary" aria-hidden />
                <span>Você tem <strong className="text-primary">{formatCurrency(cash)}</strong> livres para investir</span>
              </p>
              <Button size="sm" onClick={onInvest}>Investir</Button>
            </div>
            {cashItems.map((item) => (
              <div key={item.id} className="flex flex-wrap items-center justify-between gap-3">
                <InvestmentStatus investment={item} />
                {actionsFor(item)}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  )
}
