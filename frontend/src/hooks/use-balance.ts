import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { invalidateFinancialData } from "@/hooks/use-transactions"
import { balanceApi } from "@/services/api"
import type { BalanceItemWrite } from "@/types/balance"

const balanceKey = ["balance"] as const

export function useBalance() {
  return useQuery({ queryKey: balanceKey, queryFn: () => balanceApi.get() })
}

export function useSaveBalanceItem() {
  const queryClient = useQueryClient()
  // As parcelas de uma dívida entram nas transações.
  return useMutation({
    mutationFn: ({ id, payload }: { id: number | null; payload: BalanceItemWrite }) =>
      id === null ? balanceApi.createItem(payload) : balanceApi.updateItem(id, payload),
    onSuccess: () => invalidateFinancialData(queryClient),
  })
}

export function useDeleteBalanceItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => balanceApi.deleteItem(id),
    onSuccess: () => invalidateFinancialData(queryClient),
  })
}
