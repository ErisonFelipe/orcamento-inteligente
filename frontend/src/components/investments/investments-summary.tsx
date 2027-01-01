import { Coins, HandCoins, Landmark, TrendingDown, TrendingUp, type LucideIcon } from "lucide-react"
import type { ReactNode } from "react"

import { InvestmentStatus } from "@/components/investments/investment-status"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { formatCurrency, formatSigned } from "@/lib/format"
import { formatRate, summarize } from "@/lib/investments"
import { cn } from "@/lib/utils"
import type { InvestmentRead } from "@/types/investment"

type InvestmentsSummaryProps = {
  items: InvestmentRead[]
  cashItems: InvestmentRead[]
  onInvest: () => void
  actionsFor: (investment: InvestmentRead) => ReactNode
}

type KpiProps = { icon: LucideIcon; iconClass: string; title: string; value: string; valueClass?: string; children: ReactNode }

function Kpi({ icon: Icon, iconClass, title, value, valueClass, children }: KpiProps) {
  return (
    <Card>
      <CardContent className="gap-1.5">
        <p className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
          <span className={cn("flex size-7 shrink-0 items-center justify-center rounded-full", iconClass)}>
            <Icon className="size-4" aria-hidden />
          </span>
          {title}
        </p>
        <p className={cn("text-2xl font-bold tabular-nums", valueClass)}>{value}</p>
        <div className="space-y-0.5 text-sm text-muted-foreground">{children}</div>
      </CardContent>
    </Card>
  )
}

/** Quanto vale, quanto custou e quanto rendeu. O caixa fica em uma faixa à parte, porque não é um ativo. */
export function InvestmentsSummary({ items, cashItems, onInvest, actionsFor }: InvestmentsSummaryProps) {
  const { applied, cash, total, cost, openProfit, openRate, realized, profit, profitRate, assetCount, outdated } = summarize(items)
  const toneOf = (value: number) => (value > 0 ? "text-income" : value < 0 ? "text-expense" : undefined)
  const tone = toneOf(profit)

  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-3">
        <Kpi
          icon={Landmark} iconClass="bg-primary/10 text-primary" title="Patrimônio atual"
          value={formatCurrency(total)} valueClass="text-primary"
        >
          {openProfit !== 0 && (
            <p className={cn("font-medium", toneOf(openProfit))}>
              {formatSigned(openProfit)}{openRate !== null && ` · ${formatRate(openRate)}`}
            </p>
          )}
          <p>{cash > 0 ? `${formatCurrency(applied)} aplicados + ${formatCurrency(cash)} em caixa` : "Tudo aplicado, nada em caixa"}</p>
        </Kpi>

        <Kpi
          icon={Coins} iconClass="bg-muted-foreground/10 text-muted-foreground" title="Total investido (aportes)"
          value={formatCurrency(cost)}
        >
          <p>O custo do que você tem hoje{cash > 0 && ", incluindo o caixa"}</p>
        </Kpi>

        <Kpi
          icon={profit < 0 ? TrendingDown : TrendingUp} title="Rentabilidade acumulada"
          iconClass={profit > 0 ? "bg-income/10 text-income" : profit < 0 ? "bg-expense/10 text-expense" : "bg-muted-foreground/10 text-muted-foreground"}
          value={formatSigned(profit)} valueClass={tone}
        >
          {profit !== 0 && profitRate !== null && (
            <p className={cn("font-medium", tone)}>{formatRate(profitRate)} sobre os aportes</p>
          )}
          {realized !== 0 && <p>Inclui {formatSigned(realized)} de vendas e proventos</p>}
          {outdated === 0 ? <p>Só rendimento: aporte novo não entra aqui</p> : (
            <p>
              {outdated === assetCount
                ? "Use “Atualizar” em cada ativo para ver quanto rendeu"
                : `Falta atualizar o valor de ${outdated} de ${assetCount} ativos`}
            </p>
          )}
        </Kpi>
      </div>

      {cashItems.length > 0 && (
        <section aria-label="Caixa disponível para aporte" className="space-y-3 rounded-xl border border-dashed border-insight/50 bg-insight/10 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-insight/15 text-sky-700 dark:text-sky-400">
                <HandCoins className="size-5" aria-hidden />
              </span>
              <div>
                <p className="text-sm text-muted-foreground">Caixa disponível para aporte</p>
                <p className="font-medium">
                  Você tem <strong className="text-sky-700 dark:text-sky-400">{formatCurrency(cash)}</strong> livres para investir
                </p>
              </div>
            </div>
            <Button size="sm" className="bg-sky-700 text-white hover:bg-sky-800" onClick={onInvest}>Investir</Button>
          </div>
          {cashItems.map((item) => (
            <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 border-t border-insight/20 pt-3">
              <InvestmentStatus investment={item} />
              {actionsFor(item)}
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
