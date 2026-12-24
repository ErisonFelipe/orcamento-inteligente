import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { authApi } from "@/services/api"

export const sessionKey = ["session"] as const

export function useSession() {
  return useQuery({ queryKey: sessionKey, queryFn: () => authApi.getSession(), staleTime: Infinity })
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (password: string) => authApi.login(password),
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
