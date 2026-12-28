import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useDeleteBalanceItem, useSaveBalanceItem } from "@/hooks/use-balance"
import { addMonths, formatDate } from "@/lib/format"
import type { BalanceKind, BalanceLine } from "@/types/balance"

type BalanceItemDialogProps = {
  kind: BalanceKind
  line: BalanceLine | null
  onClose: () => void
}

type Direction = "in" | "out" | "none"

const DIRECTIONS: { value: Direction; label: string }[] = [
  { value: "in", label: "Põe dinheiro" },
  { value: "out", label: "Tira dinheiro" },
  { value: "none", label: "Nenhum" },
]

function initialDirection(line: BalanceLine | null, kind: BalanceKind): Direction {
  if (!line) return kind === "liability" ? "out" : "none"
  const flow = Number(line.monthly_flow)
  return flow > 0 ? "in" : flow < 0 ? "out" : "none"
}

function toCents(value: string): number {
  return Math.round(Number(value) * 100)
}

function tomorrow(): string {
  const day = new Date()
  day.setDate(day.getDate() + 1)
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}-${String(day.getDate()).padStart(2, "0")}`
}

export function BalanceItemDialog({ kind, line, onClose }: BalanceItemDialogProps) {
  const [name, setName] = useState(line?.name ?? "")
  const [value, setValue] = useState(line?.value ?? "")
  const [direction, setDirection] = useState<Direction>(initialDirection(line, kind))
  const [flow, setFlow] = useState(
    line && Number(line.monthly_flow) !== 0 ? String(Math.abs(Number(line.monthly_flow))) : "",
  )
  const [nextDue, setNextDue] = useState(line?.next_due ?? "")
  const save = useSaveBalanceItem()
  const remove = useDeleteBalanceItem()
  const isPending = save.isPending || remove.isPending
  const isAsset = kind === "asset"
  const hasInstallments = !isAsset && direction === "out" && Number(value) > 0
  const count = hasInstallments && Number(flow) > 0 ? Math.ceil(toCents(value) / toCents(flow)) : 0

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const amount = direction === "none" ? 0 : Number(flow) * (direction === "out" ? -1 : 1)
    try {
      await save.mutateAsync({
        id: line?.id ?? null,
        payload: {
          kind, name: name.trim(), value: Number(value).toFixed(2), monthly_flow: amount.toFixed(2),
          next_due: hasInstallments ? nextDue : null,
        },
      })
      toast.success("Balanço atualizado", { description: name })
      onClose()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao salvar")
    }
  }

  async function handleRemove(id: number) {
    try {
      await remove.mutateAsync(id)
      toast.success("Item excluído", { description: name })
      onClose()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao excluir")
    }
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{line ? "Editar" : "Adicionar"} {isAsset ? "bem" : "dívida"}</DialogTitle>
          <DialogDescription>
            {isAsset
              ? "Saldo em conta e investimentos já entram sozinhos."
              : "As parcelas entram nas transações sozinhas. Compras parceladas que você já lançou não precisam ser cadastradas aqui."}
          </DialogDescription>
        </DialogHeader>

        <form id="balance-form" onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="balance-name">Nome</Label>
            <Input
              id="balance-name" required maxLength={100} pattern=".*\S.*" autoComplete="off" autoFocus
              placeholder={isAsset ? "Ex.: Carro, casa, dinheiro a receber" : "Ex.: Financiamento, empréstimo"}
              value={name} onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="balance-value">{isAsset ? "Quanto vale hoje (R$)" : "Quanto falta pagar, somando as parcelas (R$)"}</Label>
            <Input
              id="balance-value" type="number" min="0" step="0.01" required
              value={value} onChange={(e) => setValue(e.target.value)}
            />
          </div>
          <fieldset className="space-y-2">
            <legend className="mb-1.5 text-sm font-medium">Efeito no seu bolso todo mês</legend>
            <div className="flex flex-wrap gap-2">
              {DIRECTIONS.map((option) => (
                <Button
                  key={option.value} type="button" size="sm"
                  variant={direction === option.value ? "default" : "outline"}
                  aria-pressed={direction === option.value}
                  onClick={() => setDirection(option.value)}
                >
                  {option.label}
                </Button>
              ))}
            </div>
            {direction !== "none" && (
              <Input
                aria-label="Valor por mês (R$)" placeholder="Valor por mês (R$)"
                type="number" min="0.01" step="0.01" required
                value={flow} onChange={(e) => setFlow(e.target.value)}
              />
            )}
          </fieldset>
          {hasInstallments && (
            <div className="space-y-1.5">
              <Label htmlFor="balance-due">Data da próxima parcela</Label>
              <Input
                id="balance-due" type="date" required min={tomorrow()}
                value={nextDue} onChange={(e) => setNextDue(e.target.value)}
              />
              {nextDue && count > 0 && (
                <p className="text-sm text-muted-foreground">
                  {count === 1 ? "Falta 1 parcela" : `Faltam ${count} parcelas`}, a última em{" "}
                  {formatDate(addMonths(nextDue, count - 1))}.
                </p>
              )}
            </div>
          )}
        </form>

        <DialogFooter className="gap-2">
          {line?.id != null && (
            <Button type="button" variant="outline" disabled={isPending} onClick={() => handleRemove(line.id as number)}>
              Excluir
            </Button>
          )}
          <Button type="submit" form="balance-form" disabled={isPending}>
            {save.isPending ? "Salvando..." : "Salvar"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
