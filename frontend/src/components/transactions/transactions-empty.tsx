import { ReceiptText } from "lucide-react"
import { Link } from "react-router-dom"

import { countedTransactionsPath } from "@/components/balance/automatic-lines"
import { useTransactions } from "@/hooks/use-transactions"
import { formatCurrency, toIsoDate } from "@/lib/format"

/**
 * Lista vazia. Se há transações em outros meses, avisa: elas contam no saldo e
 * no patrimônio, e um mês vazio faria parecer que não existem.
 */
export function TransactionsEmpty({ isFiltered }: { isFiltered: boolean }) {
  const { data } = useTransactions({ limit: 1, date_to: toIsoDate() })
  const others = data?.total ?? 0
  const sum = Number(data?.total_income ?? 0) - Number(data?.total_expense ?? 0)

  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-border px-6 py-16 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/10 text-primary">
        <ReceiptText className="h-8 w-8" />
      </div>

      <h2 className="mt-4 text-lg font-semibold">
        {isFiltered ? "Nada encontrado com esses filtros" : others > 0 ? "Nenhuma transação neste período" : "Nenhuma transação ainda"}
      </h2>
      {others > 0 ? (
        <>
          <p className="mt-1 max-w-sm text-sm text-muted-foreground">
            {others === 1 ? "Há 1 transação" : `Há ${others} transações`} até hoje, somando todos os meses. O resultado delas,{" "}
            <span className="font-medium text-foreground">{formatCurrency(sum)}</span>, conta no seu saldo.
          </p>
          <Link to={countedTransactionsPath()} className="mt-3 text-sm font-medium text-primary hover:underline">
            Ver todas
          </Link>
        </>
      ) : (
        <p className="mt-1 max-w-sm text-sm text-muted-foreground">
          Comece registrando sua primeira receita ou despesa pelo botão
          <span className="mx-1 font-medium text-foreground">"Nova transação"</span>
          no topo da página.
        </p>
      )}
    </div>
  )
}
