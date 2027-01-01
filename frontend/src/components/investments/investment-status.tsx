import { Clock } from "lucide-react"
import { useState } from "react"

import { SettleDialog } from "@/components/investments/settle-dialog"
import { formatCurrency, formatDate } from "@/lib/format"
import { isCash } from "@/lib/investments"
import type { InvestmentRead } from "@/types/investment"

/** Quando foi aplicado e, se o débito na conta ainda não foi confirmado, o atalho para dar baixa. */
export function InvestmentStatus({ investment }: { investment: InvestmentRead }) {
  const [isOpen, setIsOpen] = useState(false)
  const pending = Number(investment.pending_debit)
  const isPartial = pending < Number(investment.amount)

  return (
    <div className="space-y-1.5">
      <p className="text-xs text-muted-foreground">
        {isCash(investment)
          ? `${investment.rate ? `Rende ${investment.rate}` : "Saldo transitório, sem rendimento informado"} · Em caixa desde`
          : `${investment.type} · Aplicado em`}{" "}
        {formatDate(investment.date)}
      </p>
      {pending > 0 && (
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-400/15 px-2 py-0.5 font-medium text-amber-700 dark:text-amber-400">
            <Clock className="size-3" aria-hidden />
            Aguardando débito na conta{isPartial && `: ${formatCurrency(pending)}`}
          </span>
          <button
            type="button" className="font-medium text-primary hover:underline" onClick={() => setIsOpen(true)}
            aria-label={`Dar baixa no banco: ${investment.name}`}
          >
            Dar baixa no banco
          </button>
        </div>
      )}
      {isOpen && <SettleDialog investment={investment} onClose={() => setIsOpen(false)} />}
    </div>
  )
}
