import { FileUp, ReceiptText, X } from "lucide-react"
import { Link } from "react-router-dom"

import { countedTransactionsPath } from "@/components/balance/automatic-lines"
import { Button, buttonVariants } from "@/components/ui/button"
import { useTransactions } from "@/hooks/use-transactions"
import { formatCurrency, formatMonth, toIsoDate } from "@/lib/format"
import { wholeMonth } from "@/lib/transaction-filters"
import type { TransactionFilters } from "@/types/transaction"

type TransactionsEmptyProps = { filters: TransactionFilters; isFiltered: boolean; onClear: () => void }

/**
 * Lista vazia. Se há transações em outros meses, avisa: elas contam no saldo e
 * no patrimônio, e um mês vazio faria parecer que não existem.
 */
export function TransactionsEmpty({ filters, isFiltered, onClear }: TransactionsEmptyProps) {
  const { data } = useTransactions({ limit: 1, date_to: toIsoDate() })
  const others = data?.total ?? 0
  const sum = Number(data?.total_income ?? 0) - Number(data?.total_expense ?? 0)
  const period = wholeMonth(filters) ? `em ${formatMonth(filters.date_from!)}` : "neste período"

  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border px-6 py-16 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/10 text-primary">
        <ReceiptText className="h-8 w-8" />
      </div>

      <h2 className="mt-4 text-lg font-semibold">
        {isFiltered ? `Nenhuma transação ${period} com esses filtros` : others > 0 ? `Nenhuma transação ${period}` : "Nenhuma transação ainda"}
      </h2>
      {isFiltered ? null : others > 0 ? (
        <p className="mt-1 max-w-sm text-sm text-muted-foreground">
          {others === 1 ? "Há 1 transação" : `Há ${others} transações`} até hoje, somando todos os meses. O resultado delas,{" "}
          <span className="font-medium text-foreground">{formatCurrency(sum)}</span>, conta no seu saldo.
        </p>
      ) : (
        <p className="mt-1 max-w-sm text-sm text-muted-foreground">
          Importe o extrato do seu banco ou registre a primeira em "Nova transação", no topo da página.
        </p>
      )}
      <div className="mt-4 flex flex-wrap justify-center gap-2">
        {isFiltered && <Button onClick={onClear}><X /> Limpar filtros</Button>}
        {!isFiltered && others > 0 && (
          <Link to={countedTransactionsPath()} className={buttonVariants({ variant: "outline" })}>Ver todas</Link>
        )}
        <Link to="/import" className={buttonVariants({ variant: "outline" })}><FileUp /> Importar extrato</Link>
      </div>
    </div>
  )
}
