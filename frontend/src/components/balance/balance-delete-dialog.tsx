import { useNavigate } from "react-router-dom"
import { toast } from "sonner"

import type { AutomaticLine } from "@/components/balance/automatic-lines"
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter,
  AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { useDeleteBalanceItem } from "@/hooks/use-balance"
import type { BalanceKind, BalanceLine } from "@/types/balance"

type BalanceDeleteDialogProps = {
  kind: BalanceKind
  line: BalanceLine
  /** Presente nas linhas calculadas pelo app, que só somem quando a origem delas é excluída. */
  automatic?: AutomaticLine
  onClose: () => void
}

export function BalanceDeleteDialog({ kind, line, automatic, onClose }: BalanceDeleteDialogProps) {
  const navigate = useNavigate()
  const remove = useDeleteBalanceItem()

  function handleRemove(id: number) {
    remove.mutate(id, {
      onSuccess: () => {
        toast.success("Item excluído", { description: line.name })
        onClose()
      },
      onError: (err) => toast.error(err instanceof Error ? err.message : "Erro ao excluir"),
    })
  }

  return (
    <AlertDialog open onOpenChange={(open) => !open && onClose()}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Excluir {line.name}?</AlertDialogTitle>
          <AlertDialogDescription>
            {automatic
              ? automatic.explanation
              : kind === "liability"
                ? "A dívida e as parcelas que ainda vão vencer saem de todas as abas. As já pagas continuam nas transações."
                : "O bem sai do seu patrimônio. Esta ação não pode ser desfeita."}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancelar</AlertDialogCancel>
          {automatic ? (
            <AlertDialogAction onClick={() => navigate(automatic.path())}>{automatic.action}</AlertDialogAction>
          ) : (
            <AlertDialogAction
              disabled={remove.isPending} onClick={() => handleRemove(line.id as number)}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {remove.isPending ? "Excluindo..." : "Excluir"}
            </AlertDialogAction>
          )}
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
