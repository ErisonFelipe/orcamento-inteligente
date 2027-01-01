import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { DetailFields, toDetails, toPayload } from "@/components/investments/detail-fields"
import { RadioOptions } from "@/components/investments/radio-options"
import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useUpdateInvestment } from "@/hooks/use-investments"
import { evaluateMath, parseMath } from "@/lib/evaluate-math"
import { isCash, kindOf, movedFromAccount, ORIGIN_OPTIONS, originOf } from "@/lib/investments"
import type { InvestmentRead } from "@/types/investment"

export function EditDialog({ investment, onClose }: { investment: InvestmentRead; onClose: () => void }) {
  const [name, setName] = useState(investment.name)
  const [type, setType] = useState(investment.type)
  const [date, setDate] = useState(investment.date)
  const [amount, setAmount] = useState(Number(investment.amount).toFixed(2).replace(".", ","))
  const [origin, setOrigin] = useState(originOf(investment))
  const [details, setDetails] = useState(toDetails(investment))
  const update = useUpdateInvestment()
  const cost = parseMath(amount) ?? 0
  const isCashItem = isCash(investment)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    update.mutate({
      id: investment.id,
      payload: {
        name: name.trim(), type: type.trim(), date, amount: evaluateMath(amount),
        ...toPayload(details), ...movedFromAccount(investment, cost, origin),
      },
    }, {
      onSuccess: () => {
        toast.success("Investimento atualizado")
        onClose()
      },
      onError: (err) => toast.error(err.message),
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[95dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Editar posição</DialogTitle>
          <DialogDescription>
            Corrija os dados do cadastro. Para comprar mais ou vender, use Aportar mais ou Resgatar.
          </DialogDescription>
        </DialogHeader>
        <form id="edit-investment" onSubmit={handleSubmit} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <Label htmlFor="edit-name" className="text-xs">Nome</Label>
              <Input id="edit-name" required disabled={isCashItem} value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div className="space-y-1">
              <Label htmlFor="edit-type" className="text-xs">Tipo</Label>
              <Input id="edit-type" required disabled={isCashItem} maxLength={50} list="investment-types" value={type} onChange={(e) => setType(e.target.value)} />
            </div>
            <div className="space-y-1">
              <Label htmlFor="edit-amount" className="text-xs">Total aportado (R$)</Label>
              <Input id="edit-amount" required inputMode="decimal" value={amount} onChange={(e) => setAmount(e.target.value)} />
            </div>
            <div className="space-y-1">
              <Label htmlFor="edit-date" className="text-xs">Data da aplicação</Label>
              <Input id="edit-date" type="date" required value={date} onChange={(e) => setDate(e.target.value)} />
            </div>
          </div>
          <DetailFields kind={isCashItem ? "cash" : kindOf({ type, name })} value={details} onChange={setDetails} />
          <RadioOptions legend="De onde veio o dinheiro?" value={origin} options={ORIGIN_OPTIONS} onChange={setOrigin} />
        </form>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancelar</Button>
          <Button type="submit" form="edit-investment" disabled={update.isPending || cost <= 0}>Salvar</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
