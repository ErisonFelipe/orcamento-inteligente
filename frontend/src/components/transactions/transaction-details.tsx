import { Pencil } from "lucide-react"
import { Link } from "react-router-dom"

import { DeleteTransactionButton } from "@/components/transactions/delete-transaction-button"
import { Button } from "@/components/ui/button"
import { useTransactionDialog } from "@/contexts/transaction-dialog-context"
import { formatCurrency, formatDate, formatMonth } from "@/lib/format"
import type { TransactionListItem } from "@/types/transaction"

/** O que aparece ao abrir uma linha: parcelamento, texto original do banco e ações. */
export function TransactionDetails({ transaction }: { transaction: TransactionListItem }) {
  const { openEdit } = useTransactionDialog()
  const { installment, type } = transaction
  const isExpense = type === "expense"

  const facts: [string, string][] = [["Data", formatDate(transaction.date)]]
  if (transaction.account) facts.push(["Conta", transaction.account])
  if (installment) {
    facts.push(
      [isExpense ? "Valor total" : "Soma das repetições", formatCurrency(installment.total)],
      [isExpense ? "Já pago" : "Já recebido", `${formatCurrency(installment.paid)} (${installment.paid_count} de ${installment.launched})`],
      [isExpense ? "Falta pagar" : "Falta receber", formatCurrency(installment.remaining)],
      ["Próxima", installment.next_due ? formatDate(installment.next_due) : "Nenhuma"],
      ["Termina em", formatMonth(installment.last_due)],
    )
  }

  return (
    <div className="space-y-3 bg-muted/40 px-4 py-3 text-sm">
      <dl className="grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-4">
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="font-medium">{value}</dd>
          </div>
        ))}
      </dl>
      {installment && installment.launched < installment.count && (
        <p className="text-xs text-muted-foreground">
          {installment.launched} de {installment.count} lançadas no app. Os valores acima somam só {installment.launched === 1 ? "essa" : "essas"}.
        </p>
      )}
      {transaction.description !== transaction.title && (
        <p className="break-words text-xs text-muted-foreground">No extrato: {transaction.description}</p>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" size="sm" onClick={() => openEdit(transaction)}><Pencil /> Editar</Button>
        <DeleteTransactionButton transaction={transaction} withLabel />
        {installment && installment.launched > 1 && (
          <Link
            to={`/transactions?series=${transaction.id}&period=all&sort=date_asc`}
            className="ml-auto font-medium text-primary hover:underline"
          >
            {isExpense ? "Ver todas as parcelas" : "Ver todas as repetições"}
          </Link>
        )}
      </div>
    </div>
  )
}
