import { useMutation, useQueryClient } from "@tanstack/react-query"

import { invalidateFinancialData } from "@/hooks/use-transactions"
import { importsApi } from "@/services/api"
import type { ImportItem } from "@/types/statement"

export function usePreviewStatement() {
  return useMutation({ mutationFn: (file: File) => importsApi.previewOfx(file) })
}

export function useConfirmImport() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (items: ImportItem[]) => importsApi.confirm(items),
    onSuccess: () => invalidateFinancialData(queryClient),
  })
}
