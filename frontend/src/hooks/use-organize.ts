import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { invalidateFinancialData } from "@/hooks/use-transactions"
import { organizeApi } from "@/services/api"

export function useOrganizeOverview() {
  return useQuery({ queryKey: ["organize"], queryFn: () => organizeApi.getOverview() })
}

function useOrganizeMutation<T>(mutationFn: (variables: T) => Promise<void>) {
  const queryClient = useQueryClient()
  return useMutation({ mutationFn, onSuccess: () => invalidateFinancialData(queryClient) })
}

export function useCategorizeGroup() {
  return useOrganizeMutation(({ ids, categoryId }: { ids: number[]; categoryId: number }) =>
    organizeApi.categorize(ids, categoryId),
  )
}

export function useAddOwnName() {
  return useOrganizeMutation((name: string) => organizeApi.addOwnName(name))
}

export function useDeleteOwnName() {
  return useOrganizeMutation((name: string) => organizeApi.deleteOwnName(name))
}

export function useSetCash() {
  return useOrganizeMutation((amount: string) => organizeApi.setCash(amount))
}
