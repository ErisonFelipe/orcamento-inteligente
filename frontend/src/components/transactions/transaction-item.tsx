import {
  ArrowDownRight,
  ArrowUpRight,
  Pencil,
  Trash2,
} from "lucide-react"
import { toast } from "sonner"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge" // Vamos usar o Badge do shadcn
import { useTransactionDialog } from "@/contexts/transaction-dialog-context"
import { useDeleteTransaction } from "@/hooks/use-transactions"
import { formatCurrency, formatDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { TransactionRead } from "@/types/transaction"

type TransactionItemProps = {
  transaction: TransactionRead
}

export function TransactionItem({ transaction }: TransactionItemProps) {
  const deleteMutation = useDeleteTransaction()
  const { openEdit } = useTransactionDialog()
  const isIncome = transaction.type === "income"
  const Icon = isIncome ? ArrowUpRight : ArrowDownRight

  function handleDelete() {
    deleteMutation.mutate(transaction.id, {
      onSuccess: () => {
        toast.success("Transação excluída", { description: transaction.description })
      },
      onError: (err) => {
        toast.error(err instanceof Error ? err.message : "Erro ao excluir transação")
      },
    })
  }

  return (
    <div className="group grid grid-cols-[1fr_auto] md:grid-cols-[2fr_1fr_1fr_auto] items-center gap-4 rounded-lg border border-border bg-card p-4 transition-colors hover:bg-accent/50">
      
      {/* Coluna 1: Ícone + Descrição + Categoria */}
      <div className="flex items-center gap-4 min-w-0">
        <div
          className={cn(
            "flex h-10 w-10 shrink-0 items-center justify-center rounded-full",
            isIncome ? "bg-income/10 text-income" : "bg-expense/10 text-expense",
          )}
        >
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex flex-col">
          <p className="truncate font-medium font-heading">{transaction.description}</p>
          
          {/* Categoria como Badge (Esconde no mobile para não quebrar) */}
          <div className="hidden md:flex mt-1">
            {transaction.category ? (
              <Badge 
                variant="outline" 
                className="text-[10px] px-1.5 py-0 h-4 border-0" 
                style={{ backgroundColor: `${transaction.category.color}20`, color: transaction.category.color }}
              >
                {transaction.category.name}
              </Badge>
            ) : (
              <Badge variant="secondary" className="text-[10px] px-1.5 py-0 h-4">
                Sem categoria
              </Badge>
            )}
          </div>
        </div>
      </div>

      {/* Coluna 2: Data (Apenas Desktop) */}
      <div className="hidden md:block text-sm text-muted-foreground">
        {formatDate(transaction.date)}
      </div>

      {/* Coluna 3: Valor */}
      <div className="flex items-center justify-end">
        <p
          className={cn(
            "shrink-0 text-right font-semibold font-heading",
            isIncome ? "text-income" : "text-expense",
          )}
        >
          {isIncome ? "+" : "-"} {formatCurrency(transaction.amount)}
        </p>
      </div>

      {/* Coluna 4: Ações (Sempre visível no mobile, hover no desktop) */}
      <div className="flex items-center justify-end gap-1 opacity-100 md:opacity-0 md:group-hover:opacity-100 transition-opacity">
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8 text-muted-foreground"
          onClick={() => openEdit(transaction)}
        >
          <Pencil className="h-4 w-4" />
          <span className="sr-only">Editar transação</span>
        </Button>

        <AlertDialog>
          <AlertDialogTrigger className="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground h-8 w-8 text-muted-foreground hover:text-destructive">
            <Trash2 className="h-4 w-4" />
            <span className="sr-only">Excluir transação</span>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Excluir transação?</AlertDialogTitle>
              <AlertDialogDescription>
                "{transaction.description}" será removida permanentemente.
                Esta ação não pode ser desfeita.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancelar</AlertDialogCancel>
              <AlertDialogAction
                onClick={handleDelete}
                className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              >
                {deleteMutation.isPending ? "Excluindo..." : "Excluir"}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>

    </div>
  )
}