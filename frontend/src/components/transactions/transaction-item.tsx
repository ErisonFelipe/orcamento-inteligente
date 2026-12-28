import { useState } from "react"
import {
  ArrowDownRight,
  ArrowLeftRight,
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
import { useDeleteTransaction, useTransactionSeries } from "@/hooks/use-transactions"
import { formatCurrency, formatDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { TransactionRead } from "@/types/transaction"

type TransactionItemProps = {
  transaction: TransactionRead
}

export function TransactionItem({ transaction }: TransactionItemProps) {
  const [isDeleteOpen, setIsDeleteOpen] = useState(false)
  const deleteMutation = useDeleteTransaction()
  const { data: series = [], isLoading: isSeriesLoading } = useTransactionSeries(transaction.id, isDeleteOpen)
  const isSeries = series.length > 1
  const { openEdit } = useTransactionDialog()
  const isIncome = transaction.type === "income"
  const isOwn = transaction.own_transfer
  const Icon = isOwn ? ArrowLeftRight : isIncome ? ArrowUpRight : ArrowDownRight
  const tone = isOwn ? "text-muted-foreground" : isIncome ? "text-income" : "text-expense"

  function handleDelete(wholeSeries: boolean) {
    deleteMutation.mutate({ id: transaction.id, series: wholeSeries }, {
      onSuccess: () => {
        toast.success(wholeSeries ? `${series.length} transações excluídas` : "Transação excluída", {
          description: transaction.description,
        })
        setIsDeleteOpen(false)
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
            tone, isOwn ? "bg-muted" : isIncome ? "bg-income/10" : "bg-expense/10",
          )}
        >
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex flex-col">
          <p className="truncate font-medium font-heading" title={transaction.description}>{transaction.title}</p>
          
          {/* Como o dinheiro se moveu + categoria */}
          <div className="mt-1 flex items-center gap-2 text-xs text-muted-foreground">
            {transaction.detail && <span className="truncate">{transaction.detail}</span>}
            {isOwn ? (
              <span className="shrink-0">Entre suas contas</span>
            ) : transaction.category ? (
              <Badge 
                variant="outline" 
                className="shrink-0 text-[10px] px-1.5 py-0 h-4 border-0" 
                style={{ backgroundColor: `${transaction.category.color}20`, color: transaction.category.color }}
              >
                {transaction.category.name}
              </Badge>
            ) : (
              <Badge variant="secondary" className="shrink-0 text-[10px] px-1.5 py-0 h-4">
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
            tone,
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

        <AlertDialog open={isDeleteOpen} onOpenChange={setIsDeleteOpen}>
          <AlertDialogTrigger className="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground h-8 w-8 text-muted-foreground hover:text-destructive">
            <Trash2 className="h-4 w-4" />
            <span className="sr-only">Excluir transação</span>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Excluir transação?</AlertDialogTitle>
              <AlertDialogDescription>
                {isSeries
                  ? `"${transaction.title}" faz parte de ${series.length} lançamentos, de ${formatDate(series[0].date)} a ${formatDate(series[series.length - 1].date)}. Se excluir só este, os outros continuam contando no saldo.`
                  : `"${transaction.title}" será removida permanentemente.`}{" "}
                Esta ação não pode ser desfeita.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancelar</AlertDialogCancel>
              <AlertDialogAction
                variant={isSeries ? "outline" : "default"}
                onClick={() => handleDelete(false)}
                disabled={isSeriesLoading || deleteMutation.isPending}
                className={cn(!isSeries && "bg-destructive text-destructive-foreground hover:bg-destructive/90")}
              >
                {isSeries ? "Só este" : "Excluir"}
              </AlertDialogAction>
              {isSeries && (
                <AlertDialogAction
                  onClick={() => handleDelete(true)}
                  disabled={deleteMutation.isPending}
                  className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                >
                  Todos os {series.length}
                </AlertDialogAction>
              )}
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>

    </div>
  )
}