import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { useBalance } from "@/hooks/use-balance"
import { useUpdateInvestment } from "@/hooks/use-investments"
import { formatCurrency } from "@/lib/format"
import type { InvestmentRead } from "@/types/investment"

export function SettleDialog({ investment, onClose }: { investment: InvestmentRead; onClose: () => void }) {
  const { data: balance } = useBalance()
  const update = useUpdateInvestment()
  const pending = Number(investment.pending_debit)

  function settle(fromAccount: number, message: string) {
    const { id, from_account, pending_debit } = investment
    const onError = () => toast.error("Não deu para salvar. Tente de novo.")
    update.mutate({ id, payload: { from_account: fromAccount.toFixed(2), pending_debit: "0" } }, {
      onSuccess: () => {
        onClose()
        toast.success(message, {
          action: {
            label: "Desfazer",
            onClick: () => void update.mutateAsync({ id, payload: { from_account, pending_debit } }).catch(onError),
          },
        })
      },
      onError,
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Dar baixa de {formatCurrency(pending)}?</DialogTitle>
          <DialogDescription>
            {investment.name} já conta nos seus investimentos, mas este valor ainda não foi descontado do saldo em conta do app.
          </DialogDescription>
        </DialogHeader>
        {balance && (
          <p className="rounded-md bg-muted p-3 text-sm">
            Com a baixa, o saldo em conta vai de <strong>{formatCurrency(balance.cash)}</strong> para{" "}
            <strong>{formatCurrency(Number(balance.cash) - pending)}</strong>.
          </p>
        )}
        <p className="text-sm text-muted-foreground">
          Se o saldo do app já está igual ao do banco, ou se você já tinha este investimento antes de usar o app,
          escolha “Não descontar”, para o valor não sair duas vezes.
        </p>
        <DialogFooter>
          <Button
            variant="outline" disabled={update.isPending}
            onClick={() => settle(Number(investment.from_account), "Confirmado, sem mexer no saldo")}
          >
            Não descontar
          </Button>
          <Button
            disabled={update.isPending}
            onClick={() => settle(Number(investment.from_account) + pending, `${formatCurrency(pending)} descontados do saldo`)}
          >
            Dar baixa no banco
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
