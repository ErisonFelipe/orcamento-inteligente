import { keepPreviousData, useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { toIsoDate } from "@/lib/format"
import { transactionsApi } from "@/services/api"
import type {
  BulkResult,
  ExportFormat,
  TransactionCreate,
  TransactionListQuery,
  TransactionUpdate,
  TransactionBulkCreate,
} from "@/types/transaction"

export const transactionKeys = {
  all: ["transactions"] as const,
  lists: () => [...transactionKeys.all, "list"] as const,
  list: (filters: TransactionListQuery) =>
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

/** Com `keepPrevious`, a lista atual fica na tela enquanto a nova carrega. */
export function useTransactions(filters: TransactionListQuery = {}, { keepPrevious = false } = {}) {
  return useQuery({
    queryKey: transactionKeys.list(filters),
    queryFn: () => transactionsApi.list(filters),
    placeholderData: keepPrevious ? keepPreviousData : undefined,
  })
}

/** Nomes das contas já usadas nas transações. */
export function useAccounts() {
  return useQuery({
    queryKey: [...transactionKeys.all, "accounts"],
    queryFn: () => transactionsApi.getAccounts(),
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

type UndoableAction = {
  run: () => Promise<BulkResult>
  done: (count: number) => string
  /** Aviso para quando nenhuma transação precisou mudar. */
  nothing?: string
}

/** Exclusões e ações em massa: avisa o que foi feito e oferece "Desfazer". */
export function useUndoableAction() {
  const queryClient = useQueryClient()

  function refresh() {
    invalidateFinancialData(queryClient)
    queryClient.invalidateQueries({ queryKey: ["investments"] })
  }

  async function undo(undoId: number) {
    try {
      await transactionsApi.undo(undoId)
      toast.success("Pronto, tudo como antes")
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Não foi possível desfazer")
    }
    refresh()
  }

  return useMutation({
    mutationFn: ({ run }: UndoableAction) => run(),
    onSuccess: ({ count, undo_id }, { done, nothing }) => {
      refresh()
      if (undo_id === null) {
        toast.info(nothing ?? "Nada mudou")
        return
      }
      toast.success(done(count), {
        duration: 10_000,
        action: { label: "Desfazer", onClick: () => void undo(undo_id) },
      })
    },
    onError: (err) => {
      toast.error(err instanceof Error ? err.message : "Não foi possível concluir")
    },
  })
}

/** Baixa as transações em um arquivo. */
export function useExportTransactions() {
  return useMutation({
    mutationFn: async ({ getIds, format }: { getIds: () => Promise<number[]>; format: ExportFormat }) => {
      const ids = await getIds()
      if (ids.length === 0) throw new Error("Não há transações para exportar.")
      const url = URL.createObjectURL(await transactionsApi.exportFile(ids, format))
      const link = document.createElement("a")
      link.href = url
      link.download = `transacoes-${toIsoDate()}.${format}`
      link.click()
      URL.revokeObjectURL(url)
      return ids.length
    },
    onSuccess: (count) => toast.success(count === 1 ? "1 transação exportada" : `${count} transações exportadas`),
    onError: (err) => toast.error(err instanceof Error ? err.message : "Erro ao exportar"),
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

export function useCalendarTransactions(month: number, year: number) {
  return useQuery({
    queryKey: transactionKeys.calendar(month, year),
    queryFn: () => transactionsApi.getCalendar(month, year),
  })
}