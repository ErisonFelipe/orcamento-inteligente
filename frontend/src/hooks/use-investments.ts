import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { investmentsApi } from "@/services/api"
import type { AporteCreate, EventCreate, InvestmentUpdate } from "@/types/investment"

export const investmentKeys = {
  all: ["investments"] as const,
  lists: () => [...investmentKeys.all, "list"] as const,
  events: (id: number) => [...investmentKeys.all, "events", id] as const,
}

export function useInvestments() {
  return useQuery({ queryKey: investmentKeys.lists(), queryFn: () => investmentsApi.list() })
}

export function useInvestmentEvents(id: number) {
  return useQuery({ queryKey: investmentKeys.events(id), queryFn: () => investmentsApi.listEvents(id) })
}

/** Toda mudança em investimentos pode mexer no caixa, no saldo e no patrimônio. */
function useInvestmentMutation<T, R>(mutationFn: (variables: T) => Promise<R>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: () => {
      for (const queryKey of [investmentKeys.all, ["balance"], ["dashboard"]]) {
        queryClient.invalidateQueries({ queryKey })
      }
    },
  })
}

export const useUpdateInvestment = () =>
  useInvestmentMutation(({ id, payload }: { id: number; payload: InvestmentUpdate }) => investmentsApi.update(id, payload))

export const useDeleteInvestment = () => useInvestmentMutation((id: number) => investmentsApi.delete(id))

export const useCreateAporte = () => useInvestmentMutation((payload: AporteCreate) => investmentsApi.aporte(payload))

export const useAddEvent = () =>
  useInvestmentMutation(({ id, payload }: { id: number; payload: EventCreate }) => investmentsApi.addEvent(id, payload))

export const useUndoEvent = () =>
  useInvestmentMutation(({ id, eventId }: { id: number; eventId: number }) => investmentsApi.undoEvent(id, eventId))
