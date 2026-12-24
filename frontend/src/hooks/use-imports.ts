import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { invalidateFinancialData } from "@/hooks/use-transactions"
import { importsApi } from "@/services/api"
import type { ImportItem, Opening } from "@/types/statement"

const openingsKey = ["openings"] as const

export function usePreviewStatements() {
  return useMutation({ mutationFn: (files: File[]) => importsApi.preview(files) })
}

export function usePdfLayout() {
  return useMutation({ mutationFn: (file: File) => importsApi.pdfLayout(file) })
}

export function useConfirmImport() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ items, openings }: { items: ImportItem[]; openings: Opening[] }) =>
      importsApi.confirm(items, openings),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
      queryClient.invalidateQueries({ queryKey: openingsKey })
    },
  })
}

export function useOpenings() {
  return useQuery({ queryKey: openingsKey, queryFn: () => importsApi.listOpenings() })
}

export function useDeleteOpening() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (accountId: string) => importsApi.deleteOpening(accountId),
    onSuccess: () => {
      invalidateFinancialData(queryClient)
      queryClient.invalidateQueries({ queryKey: openingsKey })
    },
  })
}
