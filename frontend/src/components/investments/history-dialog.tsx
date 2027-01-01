import { Undo2 } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Skeleton } from "@/components/ui/skeleton"
import { useInvestmentEvents, useUndoEvent } from "@/hooks/use-investments"
import { formatCurrency, formatDate } from "@/lib/format"
import { describeQuantity } from "@/lib/investments"
import type { InvestmentEvent, InvestmentRead } from "@/types/investment"

const LABELS: Record<InvestmentEvent["kind"], string> = {
  contribution: "Aporte", withdrawal: "Resgate ou venda", income: "Rendimento ou provento", valuation: "Valor atualizado para",
}

/** No caixa e nas trocas com ele, a rota diz melhor o que aconteceu. */
function describe({ kind, route }: InvestmentEvent): string {
  if (route === "position" && kind === "contribution") return "Recebido de um investimento"
  if (route === "position" && kind === "withdrawal") return "Usado em um investimento"
  if (route === "cash" && kind === "contribution") return "Aporte com o caixa"
  return LABELS[kind]
}

export function HistoryDialog({ investment, onClose }: { investment: InvestmentRead; onClose: () => void }) {
  const { data: events = [], isPending, isError } = useInvestmentEvents(investment.id)
  const undo = useUndoEvent()
  const opening = Number(investment.opening_amount)

  function handleUndo(event: InvestmentEvent) {
    undo.mutate({ id: investment.id, eventId: event.id }, {
      onSuccess: () => toast.success("Movimentação desfeita"),
      onError: (err) => toast.error(err.message),
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[95dvh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Histórico de {investment.name}</DialogTitle>
          <DialogDescription>Desfazer uma movimentação devolve o dinheiro para onde ele estava.</DialogDescription>
        </DialogHeader>
        {isPending && <Skeleton className="h-24 w-full" />}
        {isError && <p className="text-sm text-destructive">Não deu para carregar o histórico.</p>}
        {!isPending && !isError && (
          <ul className="divide-y divide-border">
            {events.map((event) => (
              <li key={event.id} className="flex items-center gap-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{describe(event)}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatDate(event.date)}
                    {Number(event.quantity_change) !== 0 && ` · ${describeQuantity(investment, Math.abs(Number(event.quantity_change)))}`}
                  </p>
                </div>
                <span className="text-sm font-medium tabular-nums">{formatCurrency(event.amount)}</span>
                {event.kind === "valuation" ? <span className="size-8" /> : (
                  <Button
                    variant="ghost" size="icon" className="size-8" disabled={undo.isPending} onClick={() => handleUndo(event)}
                    aria-label={`Desfazer ${describe(event)} de ${formatCurrency(event.amount)}`} title="Desfazer"
                  >
                    <Undo2 />
                  </Button>
                )}
              </li>
            ))}
            {opening > 0 && (
              <li className="flex items-center gap-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">Aplicação inicial</p>
                  <p className="text-xs text-muted-foreground">{formatDate(investment.date)}</p>
                </div>
                <span className="text-sm font-medium tabular-nums">{formatCurrency(opening)}</span>
                <span className="size-8" />
              </li>
            )}
          </ul>
        )}
      </DialogContent>
    </Dialog>
  )
}
