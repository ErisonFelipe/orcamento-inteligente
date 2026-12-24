import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { budgetsApi } from "@/services/api"

export const budgetKeys = {
  all: ["budgets"] as const,
  overview: (month: number, year: number) => [...budgetKeys.all, month, year] as const,
}

export function useBudgets(month: number, year: number) {
  return useQuery({
    queryKey: budgetKeys.overview(month, year),
    queryFn: () => budgetsApi.getOverview(month, year),
  })
}

export function useSetBudget() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ categoryId, limit }: { categoryId: number; limit: string }) =>
      budgetsApi.setLimit(categoryId, limit),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: budgetKeys.all }),
  })
}

export function useRemoveBudget() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (categoryId: number) => budgetsApi.removeLimit(categoryId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: budgetKeys.all }),
  })
}
