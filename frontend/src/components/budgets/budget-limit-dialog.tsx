import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useRemoveBudget, useSetBudget } from "@/hooks/use-budgets"
import { formatCurrency } from "@/lib/format"
import type { BudgetItem } from "@/types/budget"

type BudgetLimitDialogProps = {
  item: BudgetItem
  onClose: () => void
}

export function BudgetLimitDialog({ item, onClose }: BudgetLimitDialogProps) {
  const [value, setValue] = useState(item.monthly_limit ?? item.suggested_limit ?? "")
  const setMutation = useSetBudget()
  const removeMutation = useRemoveBudget()
  const isPending = setMutation.isPending || removeMutation.isPending

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    try {
      await setMutation.mutateAsync({ categoryId: item.category_id, limit: Number(value).toFixed(2) })
      toast.success("Limite salvo", { description: item.category_name })
      onClose()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao salvar o limite")
    }
  }

  async function handleRemove() {
    try {
      await removeMutation.mutateAsync(item.category_id)
      toast.success("Limite removido", { description: item.category_name })
      onClose()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao remover o limite")
    }
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>Limite de {item.category_name}</DialogTitle>
          <DialogDescription>
            {item.average === null
              ? "Ainda não há um mês completo de gastos para sugerir um valor."
              : `Sua média é ${formatCurrency(item.average)} por mês.`}
          </DialogDescription>
        </DialogHeader>

        <form id="budget-form" onSubmit={handleSubmit} className="space-y-2">
          <Label htmlFor="budget-limit">Limite mensal (R$)</Label>
          <Input
            id="budget-limit"
            type="number"
            min="0.01"
            step="0.01"
            required
            autoFocus
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
          {item.suggested_limit !== null && Number(value) !== Number(item.suggested_limit) && (
            <Button
              type="button"
              variant="link"
              size="sm"
              className="h-auto p-0"
              onClick={() => setValue(item.suggested_limit ?? "")}
            >
              Usar sugestão: {formatCurrency(item.suggested_limit)}
            </Button>
          )}
        </form>

        <DialogFooter className="gap-2">
          {item.monthly_limit !== null && (
            <Button type="button" variant="outline" onClick={handleRemove} disabled={isPending}>
              Remover limite
            </Button>
          )}
          <Button type="submit" form="budget-form" disabled={isPending}>
            {setMutation.isPending ? "Salvando..." : "Salvar"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
