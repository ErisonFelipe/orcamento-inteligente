import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { authApi } from "@/services/api"
import type { LoginPayload, RegisterPayload } from "@/types/session"

export const sessionKey = ["session"] as const

export function useSession() {
  return useQuery({ queryKey: sessionKey, queryFn: () => authApi.getSession(), staleTime: Infinity })
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: LoginPayload) => authApi.login(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: sessionKey }),
  })
}

export function useRegister() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: RegisterPayload) => authApi.register(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: sessionKey }),
  })
}

export function useLogout() {
  return useMutation({
    mutationFn: () => authApi.logout(),
    // Recarregar descarta da memória tudo o que já tinha sido buscado.
    onSuccess: () => window.location.assign("/"),
  })
}
