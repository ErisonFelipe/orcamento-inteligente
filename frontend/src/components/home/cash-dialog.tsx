import { useState, type FormEvent } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useSetCash } from "@/hooks/use-organize"

export function CashDialog({ isFirst = false, onClose }: { isFirst?: boolean; onClose: () => void }) {
  const [amount, setAmount] = useState("")
  const setCash = useSetCash()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setCash.mutate(Number(amount).toFixed(2), {
      onSuccess: () => {
        toast.success(isFirst ? "Saldo definido" : "Saldo corrigido")
        onClose()
      },
      onError: (err) => toast.error(err instanceof Error ? err.message : "Erro ao salvar"),
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{isFirst ? "Definir o saldo atual" : "Corrigir o saldo"}</DialogTitle>
          <DialogDescription>
            Abra os aplicativos dos bancos e some o saldo de todas as suas contas agora. Não inclua investimentos.
          </DialogDescription>
        </DialogHeader>
        <form id="cash-form" onSubmit={handleSubmit} className="space-y-1.5">
          <Label htmlFor="cash-amount">Saldo somado (R$)</Label>
          <Input
            id="cash-amount" type="number" step="0.01" required autoFocus
            value={amount} onChange={(e) => setAmount(e.target.value)}
          />
          <p className="text-sm text-muted-foreground">
            A diferença vira um ajuste, que não conta como receita nem despesa. Dá para excluí-lo em Importar extrato.
          </p>
        </form>
        <DialogFooter>
          <Button type="submit" form="cash-form" disabled={setCash.isPending}>
            {setCash.isPending ? "Salvando..." : "Salvar"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
