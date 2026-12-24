import { useMutation, useQuery } from "@tanstack/react-query"

import { simulationsApi } from "@/services/api"
import type { SimulationRequest } from "@/types/simulation"

export function useCutSuggestions() {
  return useQuery({
    // Sob "dashboard" para ser recalculado quando uma transação muda.
    queryKey: ["dashboard", "cut-suggestions"],
    queryFn: () => simulationsApi.getSuggestions(),
  })
}

export function useSimulation() {
  return useMutation({
    mutationFn: (payload: SimulationRequest) => simulationsApi.run(payload),
  })
}
