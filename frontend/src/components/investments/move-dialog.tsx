import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { RadioOptions } from "@/components/investments/radio-options"
import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAddEvent } from "@/hooks/use-investments"
import { parseMath } from "@/lib/evaluate-math"
import { formatCurrency, formatSigned, toIsoDate } from "@/lib/format"
import { currentValue, describeQuantity, isCash, kindOf } from "@/lib/investments"
import type { InvestmentRead, MoveKind, MoveRoute } from "@/types/investment"

type RouteOption = { value: MoveRoute; label: string; hint: string }

const TEXTS: Record<MoveKind, { title: string; description: string; amount: string; legend: string; done: string; routes: RouteOption[] }> = {
  contribution: {
    title: "Aportar mais em", description: "O valor soma ao que você já aportou e não conta como rendimento.",
    amount: "Valor do aporte (R$)", legend: "De onde veio o dinheiro?", done: "Aporte registrado",
    routes: [
      { value: "account", label: "Já saiu da minha conta", hint: "Desconta do saldo em conta agora." },
      { value: "pending", label: "Ainda vai sair da minha conta", hint: "Fica aguardando até você dar baixa." },
      { value: "cash", label: "Do caixa da corretora", hint: "" },
      { value: "none", label: "O saldo do app já está certo", hint: "Não mexe no saldo em conta." },
    ],
  },
  withdrawal: {
    title: "Resgatar / vender", description: "Informe o que você recebeu, já sem impostos e taxas.",
    amount: "Valor recebido (R$)", legend: "Para onde foi o dinheiro?", done: "Resgate registrado",
    routes: [
      { value: "account", label: "Caiu na minha conta", hint: "Soma ao saldo em conta, sem contar como receita." },
      { value: "cash", label: "Ficou no caixa da corretora", hint: "Livre para o próximo aporte." },
      { value: "none", label: "O saldo do app já inclui", hint: "Para quando o dinheiro já veio no extrato ou você já corrigiu o saldo." },
    ],
  },
  income: {
    title: "Rendimento / provento de", description: "Juros, dividendos, JCP ou aluguéis de FII.",
    amount: "Valor recebido (R$)", legend: "Para onde foi o dinheiro?", done: "Rendimento registrado",
    routes: [
      { value: "position", label: "Ficou no próprio investimento", hint: "Soma ao valor atual, como o rendimento de um CDB." },
      { value: "account", label: "Caiu na minha conta", hint: "Soma ao saldo em conta, sem contar como receita." },
      { value: "cash", label: "Ficou no caixa da corretora", hint: "Livre para o próximo aporte." },
      { value: "none", label: "O saldo do app já inclui", hint: "Para quando o dinheiro já veio no extrato ou você já corrigiu o saldo." },
    ],
  },
}

type MoveDialogProps = { investment: InvestmentRead; kind: MoveKind; cash: number; onClose: () => void }

export function MoveDialog({ investment, kind, cash, onClose }: MoveDialogProps) {
  const texts = TEXTS[kind]
  const held = Number(investment.quantity ?? 0)
  const value = currentValue(investment)
  const hasUnits = held > 0 || (kind === "contribution" && kindOf(investment) === "units")

  const [amount, setAmount] = useState("")
  const [quantity, setQuantity] = useState("")
  const [date, setDate] = useState(toIsoDate())
  const [everything, setEverything] = useState(false)
  const [route, setRoute] = useState<MoveRoute>(
    kind === "income" && (isCash(investment) || kindOf(investment) === "fixed") ? "position" : "account",
  )
  const addEvent = useAddEvent()

  const routes = texts.routes
    .filter((option) => option.value !== "cash" || (!isCash(investment) && (kind !== "contribution" || cash > 0)))
    .map((option) => (kind === "contribution" && option.value === "cash"
      ? { ...option, hint: `Você tem ${formatCurrency(cash)} livres.` } : option))

  const received = parseMath(amount) ?? 0
  const units = parseMath(quantity) ?? 0
  // A parte do custo que sai junto, a mesma conta que a API faz.
  const part = everything ? 1 : held > 0 ? units / held : received / value
  const showsProfit = kind === "withdrawal" && received > 0 && part > 0 && part <= 1

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    addEvent.mutate({
      id: investment.id,
      payload: {
        kind, route, date, amount: received.toFixed(2), everything,
        quantity: kind !== "income" && !everything && units > 0 ? units.toFixed(8) : null,
      },
    }, {
      onSuccess: () => {
        toast.success(texts.done, { description: "Dá para desfazer em Ver histórico." })
        onClose()
      },
      onError: (err) => toast.error(err.message),
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[95dvh] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{texts.title} {investment.name}</DialogTitle>
          <DialogDescription>{texts.description}</DialogDescription>
        </DialogHeader>
        <form id="move-form" onSubmit={handleSubmit} className="space-y-4">
          {kind === "withdrawal" && (
            <p className="rounded-md bg-muted p-3 text-sm">
              Você tem <strong>{formatCurrency(value)}</strong>{held > 0 && <> em {describeQuantity(investment, held)}</>}.
            </p>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="move-amount">{texts.amount}</Label>
              <Input id="move-amount" required autoFocus inputMode="decimal" placeholder="Ex: 150,00" value={amount} onChange={(e) => setAmount(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="move-date">Data</Label>
              <Input id="move-date" type="date" required max={toIsoDate()} value={date} onChange={(e) => setDate(e.target.value)} />
            </div>
            {hasUnits && kind !== "income" && !everything && (
              <div className="space-y-1.5">
                <Label htmlFor="move-quantity">{kind === "contribution" ? "Quantidade comprada" : "Quantidade vendida"}</Label>
                <Input id="move-quantity" required={held > 0} inputMode="decimal" placeholder="Ex: 10" value={quantity} onChange={(e) => setQuantity(e.target.value)} />
              </div>
            )}
          </div>
          {kind === "withdrawal" && (
            <label className="flex items-center gap-3 text-sm">
              <input type="checkbox" className="size-4 accent-primary" checked={everything} onChange={(e) => setEverything(e.target.checked)} />
              Resgatei tudo e encerrei este investimento
            </label>
          )}
          {showsProfit && (
            <p className="text-sm text-muted-foreground">
              Resultado deste resgate: <strong className="text-foreground">{formatSigned(received - Number(investment.amount) * part)}</strong>
            </p>
          )}
          <RadioOptions legend={texts.legend} value={route} options={routes} onChange={setRoute} />
        </form>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancelar</Button>
          <Button type="submit" form="move-form" disabled={addEvent.isPending || received < 0.01}>Salvar</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
