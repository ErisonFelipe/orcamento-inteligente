import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useUpdateInvestment } from "@/hooks/use-investments"
import { parseMath } from "@/lib/evaluate-math"
import { formatCurrency } from "@/lib/format"
import { currentValue, describeQuantity } from "@/lib/investments"
import type { InvestmentRead } from "@/types/investment"

/** Com a quantidade informada, pede o preço de uma ação; sem ela, o valor total. */
export function ValueDialog({ investment, onClose }: { investment: InvestmentRead; onClose: () => void }) {
  const quantity = Number(investment.quantity ?? 0)
  const [text, setText] = useState("")
  const update = useUpdateInvestment()
  const typed = parseMath(text)
  const total = typed === null ? null : quantity > 0 ? typed * quantity : typed

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (total === null) return
    update.mutate({ id: investment.id, payload: { current_value: total.toFixed(2) } }, {
      onSuccess: () => {
        toast.success("Valor atualizado")
        onClose()
      },
      onError: (err) => toast.error(err.message),
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>Atualizar valor de {investment.name}</DialogTitle>
          <DialogDescription>Hoje está em {formatCurrency(currentValue(investment))}. O que você aportou não muda.</DialogDescription>
        </DialogHeader>
        <form id="value-form" onSubmit={handleSubmit} className="space-y-1.5">
          <Label htmlFor="new-value">{quantity > 0 ? "Preço atual de cada uma (R$)" : "Valor atual total (R$)"}</Label>
          <Input id="new-value" required autoFocus inputMode="decimal" placeholder="Ex: 38,86" value={text} onChange={(e) => setText(e.target.value)} />
          {quantity > 0 && total !== null && (
            <p className="text-sm text-muted-foreground">{describeQuantity(investment, quantity)} valem {formatCurrency(total)}</p>
          )}
        </form>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancelar</Button>
          <Button type="submit" form="value-form" disabled={update.isPending || total === null || total < 0}>Salvar</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
