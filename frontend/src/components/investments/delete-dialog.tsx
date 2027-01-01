import { toast } from "sonner"

import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { useDeleteInvestment } from "@/hooks/use-investments"
import type { InvestmentRead } from "@/types/investment"

export function DeleteDialog({ investment, onClose }: { investment: InvestmentRead; onClose: () => void }) {
  const remove = useDeleteInvestment()

  return (
    <AlertDialog open onOpenChange={(open) => !open && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Excluir {investment.name}?</AlertDialogTitle>
          <AlertDialogDescription>
            O investimento e o histórico dele somem, como se nunca tivessem existido, e o saldo volta ao que era. Não dá
            para desfazer. Se você vendeu ou resgatou, use Resgatar / Vender.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancelar</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive" disabled={remove.isPending}
            onClick={() => remove.mutate(investment.id, {
              onSuccess: () => {
                toast.success("Investimento excluído")
                onClose()
              },
              onError: (err) => toast.error(err.message),
            })}
          >
            Excluir
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
