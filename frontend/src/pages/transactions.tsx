import { useEffect, useMemo, useState } from "react"
import { useSearchParams } from "react-router-dom"

import { BulkBar } from "@/components/transactions/bulk-bar"
import { PeriodPicker } from "@/components/transactions/period-picker"
import { TransactionsEmpty } from "@/components/transactions/transactions-empty"
import { TransactionsError } from "@/components/transactions/transactions-error"
import { TransactionsFilters } from "@/components/transactions/transactions-filters"
import { TransactionsList } from "@/components/transactions/transactions-list"
import { TransactionsMenu } from "@/components/transactions/transactions-menu"
import { TransactionsPagination } from "@/components/transactions/transactions-pagination"
import { TransactionsListSkeleton, TransactionsSummarySkeleton } from "@/components/transactions/transactions-states"
import { TransactionsSummary } from "@/components/transactions/transactions-summary"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { useTransactions } from "@/hooks/use-transactions"
import { activeFilters, readFilters, readSort, SORTS, type FilterChanges } from "@/lib/transaction-filters"
import { cn } from "@/lib/utils"
import { transactionsApi } from "@/services/api"
import type { TransactionSort } from "@/types/transaction"

const PAGE_SIZE = 25
const PERIOD_KEYS = ["date_from", "date_to", "period"]

export function TransactionsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const filters = useMemo(() => readFilters(searchParams), [searchParams])
  const sort = readSort(searchParams)
  const page = Math.max(1, Math.floor(Number(searchParams.get("page"))) || 1)
  const active = activeFilters(filters)

  const { data, isLoading, isError, error, refetch, isFetching } = useTransactions(
    { ...filters, sort, skip: (page - 1) * PAGE_SIZE, limit: PAGE_SIZE }, { keepPrevious: true },
  )
  const items = data?.items ?? []
  const total = data?.total ?? 0

  // A seleção vale entre páginas, mas não sobrevive a uma troca de filtros:
  // ninguém quer excluir o que não está mais vendo.
  const filtersKey = JSON.stringify(filters)
  const [selection, setSelection] = useState({ filtersKey, ids: new Set<number>() })
  const selected = selection.filtersKey === filtersKey ? selection.ids : new Set<number>()
  const setSelected = (ids: Iterable<number>) => setSelection({ filtersKey, ids: new Set(ids) })
  const isPageSelected = items.length > 0 && items.every((item) => selected.has(item.id))

  function updateParams(changes: FilterChanges, keepPage = false) {
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev)
      for (const [key, value] of Object.entries(changes)) {
        next.delete(key)
        for (const item of Array.isArray(value) ? value : value === undefined ? [] : [value]) next.append(key, item)
      }
      if (!keepPage) next.delete("page")
      return next
    })
  }

  /** Limpa tudo menos o período e a ordem. Parcelas da mesma compra voltam ao mês atual. */
  function clearFilters() {
    setSearchParams((prev) => new URLSearchParams(
      [...prev].filter(([key]) => key === "sort" || (!prev.has("series") && PERIOD_KEYS.includes(key))),
    ))
  }

  function handlePageChange(newPage: number) {
    updateParams({ page: String(newPage) }, true)
    window.scrollTo({ top: 0, behavior: "smooth" })
  }

  function handleSelect(ids: number[], isOn: boolean) {
    const next = new Set(selected)
    for (const id of ids) {
      if (isOn) next.add(id)
      else next.delete(id)
    }
    setSelected(next)
  }

  // Excluir o que havia na última página deixaria a pessoa em uma página vazia.
  const lastPage = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const isPastEnd = data !== undefined && !isFetching && page > lastPage
  useEffect(() => {
    if (isPastEnd) updateParams({ page: String(lastPage) }, true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isPastEnd, lastPage])

  return (
    <div className={cn("space-y-6", selected.size > 0 && "pb-24")}>
      <div className="flex items-start justify-between gap-2">
        <PeriodPicker filters={filters} onChange={updateParams} />
        <TransactionsMenu filters={filters} />
      </div>

      <TransactionsFilters filters={filters} active={active} onChange={updateParams} onClear={clearFilters} />

      {isLoading ? (
        <>
          <TransactionsSummarySkeleton />
          <TransactionsListSkeleton rows={10} />
        </>
      ) : isError ? (
        <TransactionsError error={error} onRetry={() => refetch()} />
      ) : (
        <div className={cn("space-y-6", isFetching && "opacity-60 transition-opacity")}>
          <TransactionsSummary
            income={Number(data?.total_income ?? 0)} expense={Number(data?.total_expense ?? 0)}
            isFiltered={active.length > 0} type={filters.type} onTypeChange={(type) => updateParams({ type })}
          />

          {total === 0 ? (
            <TransactionsEmpty filters={filters} isFiltered={active.length > 0} onClear={clearFilters} />
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-muted-foreground">
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1 pl-3 sm:pl-4">
                  <input
                    type="checkbox" className="size-4 accent-primary" aria-label="Selecionar todas desta página"
                    checked={isPageSelected} onChange={(e) => handleSelect(items.map((item) => item.id), e.target.checked)}
                  />
                  <p>
                    {total} {total === 1 ? "transação encontrada" : "transações encontradas"}
                    {active.length > 0 && ` · ${active.length} ${active.length === 1 ? "filtro ativo" : "filtros ativos"}`}
                  </p>
                  {isPageSelected && selected.size < total && (
                    <Button
                      variant="link" size="sm" className="h-auto p-0"
                      onClick={async () => setSelected(await transactionsApi.getIds(filters))}
                    >
                      Selecionar todas as {total}
                    </Button>
                  )}
                </div>
                <Select value={sort} onValueChange={(value) => updateParams({ sort: value as TransactionSort })}>
                  <SelectTrigger aria-label="Ordenar por" className="h-9 w-44">
                    <SelectValue>{SORTS[sort]}</SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    {Object.entries(SORTS).map(([value, label]) => <SelectItem key={value} value={value}>{label}</SelectItem>)}
                  </SelectContent>
                </Select>
              </div>

              <TransactionsList
                items={items} dayTotals={data?.day_totals ?? {}} byDay={sort === "date_desc" || sort === "date_asc"}
                selected={selected} onSelect={handleSelect}
              />
              <TransactionsPagination page={page} pageSize={PAGE_SIZE} total={total} onPageChange={handlePageChange} />
            </div>
          )}
        </div>
      )}

      {selected.size > 0 && <BulkBar ids={[...selected]} onClear={() => setSelected([])} />}
    </div>
  )
}
