import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query"

import { transactionsApi } from "@/services/api"
import type {
  TransactionCreate,
  TransactionFilters,
  TransactionUpdate,
  TransactionBulkCreate,
} from "@/types/transaction"

export const transactionKeys = {
  all: ["transactions"] as const,
  lists: () => [...transactionKeys.all, "list"] as const,
  list: (filters: TransactionFilters) =>
    [...transactionKeys.lists(), filters] as const,
  details: () => [...transactionKeys.all, "detail"] as const,
  detail: (id: number) => [...transactionKeys.details(), id] as const,
    calendar: (month: number, year: number) => [...transactionKeys.all, "calendar", month, year] as const,
}

// Toda mudança em transações altera também as telas calculadas a partir delas.
export function invalidateFinancialData(queryClient: QueryClient) {
  queryClient.invalidateQueries({ queryKey: transactionKeys.all })
  queryClient.invalidateQueries({ queryKey: ["dashboard"] })
  queryClient.invalidateQueries({ queryKey: ["budgets"] })
  queryClient.invalidateQueries({ queryKey: ["balance"] })
  queryClient.invalidateQueries({ queryKey: ["organize"] })
  queryClient.invalidateQueries({ queryKey: ["openings"] })
}

export function useTransactions(filters: TransactionFilters = {}) {
  return useQuery({
    queryKey: transactionKeys.list(filters),
    queryFn: () => transactionsApi.list(filters),
  })
}

export function useTransaction(id: number) {
  return useQuery({
    queryKey: transactionKeys.detail(id),
    queryFn: () => transactionsApi.get(id),
    enabled: id > 0,
  })
}

/** As parcelas ou repetições criadas junto com a transação, inclusive ela. */
export function useTransactionSeries(id: number, enabled: boolean) {
  return useQuery({
    queryKey: [...transactionKeys.detail(id), "series"],
    queryFn: () => transactionsApi.getSeries(id),
    enabled,
  })
}

export function useCreateTransaction() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: TransactionCreate) => transactionsApi.create(payload),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
    },
  })
}

export function useUpdateTransaction() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: TransactionUpdate }) =>
      transactionsApi.update(id, payload),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
    },
  })
}

export function useDeleteTransaction() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, series }: { id: number; series: boolean }) => transactionsApi.delete(id, series),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
    },
  })
}

export function useCreateBulkTransaction() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: TransactionBulkCreate) => transactionsApi.createBulk(payload),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
    },
  })
}

export function useClearAllTransactions() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => transactionsApi.clearAll(),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
      queryClient.invalidateQueries({ queryKey: ["investments"] })
    },
  })
}

export function useCalendarTransactions(month: number, year: number) {
  return useQuery({
    queryKey: transactionKeys.calendar(month, year),
    queryFn: () => transactionsApi.getCalendar(month, year),
  })
}