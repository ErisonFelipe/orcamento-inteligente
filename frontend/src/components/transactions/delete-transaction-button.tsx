import { Trash2 } from "lucide-react"
import { useState } from "react"

import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import { useTransactionSeries, useUndoableAction } from "@/hooks/use-transactions"
import { formatDate } from "@/lib/format"
import { transactionsApi } from "@/services/api"
import type { TransactionListItem } from "@/types/transaction"

type DeleteTransactionButtonProps = { transaction: TransactionListItem; withLabel?: boolean }

/**
 * Exclui na hora, com "Desfazer" no aviso. Só pergunta quando há parcelas ou
 * repetições, porque aí é preciso escolher o que excluir.
 */
export function DeleteTransactionButton({ transaction, withLabel = false }: DeleteTransactionButtonProps) {
  const [isOpen, setIsOpen] = useState(false)
  const action = useUndoableAction()
  const { data: series = [], isLoading } = useTransactionSeries(transaction.id, isOpen)
  const isSeries = series.length > 1

  function handleDelete(ids: number[]) {
    setIsOpen(false)
    action.mutate({
      run: () => transactionsApi.deleteMany(ids),
      done: (count) => (count === 1 ? `“${transaction.title}” excluída` : `${count} transações excluídas`),
      nothing: "Esta transação já tinha sido excluída",
    })
  }

  return (
    <>
      <Button
        variant={withLabel ? "outline" : "ghost"} size={withLabel ? "sm" : "icon-sm"} disabled={action.isPending}
        className={withLabel ? "text-destructive" : "text-muted-foreground hover:text-destructive"}
        onClick={() => (transaction.installment ? setIsOpen(true) : handleDelete([transaction.id]))}
        aria-label={`Excluir ${transaction.title}`} title="Excluir"
      >
        <Trash2 /> {withLabel && "Excluir"}
      </Button>

      <AlertDialog open={isOpen} onOpenChange={setIsOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{isSeries ? "Excluir só esta ou todas?" : "Excluir esta parcela?"}</AlertDialogTitle>
            <AlertDialogDescription>
              {isSeries
                ? `“${transaction.title}” faz parte de ${series.length} lançamentos, de ${formatDate(series[0].date)} a ${formatDate(series[series.length - 1].date)}. Se excluir só este, os outros continuam contando no saldo.`
                : `“${transaction.title}” deixa de contar no saldo e nas previsões.`}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              variant={isSeries ? "outline" : "destructive"} disabled={isLoading}
              onClick={() => handleDelete([transaction.id])}
            >
              {isSeries ? "Só esta" : "Excluir"}
            </AlertDialogAction>
            {isSeries && (
              <AlertDialogAction variant="destructive" onClick={() => handleDelete(series.map((t) => t.id))}>
                Todas as {series.length}
              </AlertDialogAction>
            )}
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
