import { useState, useEffect, useMemo } from "react"
import { useSearchParams } from "react-router-dom"
import { Trash2, Loader2 } from "lucide-react"
import { toast } from "sonner"

import { useTransactions, useClearAllTransactions } from "@/hooks/use-transactions"
import { useDebounce } from "@/hooks/use-debounce"
import { formatDate } from "@/lib/format"
import { MonthSelector } from "@/components/layout/month-selector"
import { TransactionsSummary } from "@/components/transactions/transactions-summary"
import { TransactionsList } from "@/components/transactions/transactions-list"
import { TransactionsEmpty } from "@/components/transactions/transactions-empty"
import { TransactionsError } from "@/components/transactions/transactions-error"
import { TransactionsFilters } from "@/components/transactions/transactions-filters"
import { TransactionsPagination } from "@/components/transactions/transactions-pagination"
import {
  TransactionsListSkeleton,
  TransactionsSummarySkeleton,
} from "@/components/transactions/transactions-states"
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
import type { TransactionFilters, TransactionType } from "@/types/transaction"

const LIMIT = 10

export function TransactionsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const clearAllMutation = useClearAllTransactions()

  // Estado para controlar o modal de excluir tudo
  const [isClearDialogOpen, setIsClearDialogOpen] = useState(false)

  const page = Number(searchParams.get("page")) || 1
  const type = (searchParams.get("type") as TransactionType | null) ?? undefined
  const category = searchParams.get("category") ?? undefined
  const dateFrom = searchParams.get("date_from") ?? undefined
  const dateTo = searchParams.get("date_to") ?? undefined

  const [currentDate, setCurrentDate] = useState(() => {
    if (dateFrom) {
      const [y, m] = dateFrom.split("-").map(Number)
      return { month: m, year: y }
    }
    const today = new Date()
    return { month: today.getMonth() + 1, year: today.getFullYear() }
  })

  const [searchCategory, setSearchCategory] = useState(category ?? "")
  const debouncedCategory = useDebounce(searchCategory, 500)

  useEffect(() => {
    if (!dateFrom && !dateTo && page === 1) {
      handleMonthChange(currentDate.month, currentDate.year)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dateFrom, dateTo, page])

  useEffect(() => {
    if (debouncedCategory === (category ?? "")) return
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev)
      if (debouncedCategory) next.set("category", debouncedCategory)
      else next.delete("category")
      next.set("page", "1")
      return next
    })
  }, [debouncedCategory, category, setSearchParams])

  function handleMonthChange(month: number, year: number) {
    setCurrentDate({ month, year })
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev)
      const from = `${year}-${String(month).padStart(2, '0')}-01`
      const lastDay = new Date(year, month, 0).getDate()
      const to = `${year}-${String(month).padStart(2, '0')}-${String(lastDay).padStart(2, '0')}`
      next.set("date_from", from)
      next.set("date_to", to)
      next.set("page", "1")
      return next
    })
  }

  const filters: TransactionFilters = useMemo(() => {
    return {
      skip: (page - 1) * LIMIT,
      limit: LIMIT,
      type,
      category,
      date_from: dateFrom,
      date_to: dateTo,
    }
  }, [page, type, category, dateFrom, dateTo])

  const { data, isLoading, isError, error, refetch, isFetching } = useTransactions(filters)

  function handleFilterChange(newFilters: TransactionFilters) {
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev)
      Object.entries(newFilters).forEach(([key, value]) => {
        if (value === undefined || value === "") next.delete(key)
        else next.set(key, String(value))
      })
      next.set("page", "1")
      return next
    })
  }

  function handlePageChange(newPage: number) {
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev)
      next.set("page", String(newPage))
      return next
    })
    window.scrollTo({ top: 0, behavior: "smooth" })
  }

  function handleClearAll() {
    clearAllMutation.mutate(undefined, {
      onSuccess: () => {
        toast.success("Todas as transações foram excluídas.")
        setIsClearDialogOpen(false) // Fecha o modal após sucesso
      },
      onError: () => {
        toast.error("Erro ao excluir as transações.")
        setIsClearDialogOpen(false) // Fecha mesmo com erro para não travar a tela
      }
    })
  }

  const totalPages = data ? Math.ceil(data.total / LIMIT) : 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between gap-4">
          <MonthSelector 
            month={currentDate.month} 
            year={currentDate.year} 
            onChange={handleMonthChange} 
            label={!dateFrom && dateTo ? `Tudo até ${formatDate(dateTo)}` : undefined}
          />
          
          {/* MODAL CONTROLADO PELO ESTADO */}
          <AlertDialog open={isClearDialogOpen} onOpenChange={setIsClearDialogOpen}>
            <AlertDialogTrigger className="inline-flex items-center justify-center gap-2 rounded-md text-sm font-medium transition-colors text-muted-foreground hover:bg-destructive/10 hover:text-destructive h-9 px-3 hidden sm:flex disabled:opacity-50">
              {clearAllMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
              Excluir todas
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle className="text-destructive">Excluir TODAS as transações?</AlertDialogTitle>
                <AlertDialogDescription>
                  Esta ação é <strong>permanente e irreversível</strong>. 
                  Todo o seu histórico de receitas e despesas será apagado do banco de dados.
                  Seus investimentos e categorias <strong>não</strong> serão afetados.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancelar</AlertDialogCancel>
                <AlertDialogAction onClick={handleClearAll} className="bg-destructive text-destructive-foreground hover:bg-destructive/90">
                  Sim, excluir tudo
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </div>

        <TransactionsFilters
          filters={{ type, category, date_from: dateFrom, date_to: dateTo }}
          onChange={handleFilterChange}
          searchCategory={searchCategory}
          onSearchCategoryChange={setSearchCategory}
        />
      </div>

      <div className={isFetching && !isLoading ? "opacity-60 transition-opacity" : ""}>
        {isLoading ? (
          <>
            <TransactionsSummarySkeleton />
            <div className="mt-6">
              <TransactionsListSkeleton rows={LIMIT} />
            </div>
          </>
        ) : isError ? (
          <TransactionsError error={error} onRetry={() => refetch()} />
        ) : (
          <>
            <TransactionsSummary 
              income={data?.total_income ?? "0"} 
              expense={data?.total_expense ?? "0"} 
              balance={(Number(data?.total_income ?? 0) - Number(data?.total_expense ?? 0)).toFixed(2)} 
            />

            {(data?.items?.length ?? 0) === 0 ? (
              <div className="mt-6">
                <TransactionsEmpty isFiltered={Boolean(type || category)} />
              </div>
            ) : (
              <div className="mt-6 space-y-4">
                <p className="text-sm text-muted-foreground">
                  {data?.total} {data?.total === 1 ? "transação encontrada" : "transações encontradas"}
                </p>
                <TransactionsList items={data?.items ?? []} />
                
                <TransactionsPagination
                  currentPage={page}
                  totalPages={totalPages}
                  onPageChange={handlePageChange}
                />
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}