import { useEffect, type ReactNode } from "react"
import { useQueryClient } from "@tanstack/react-query"
import { Loader2 } from "lucide-react"

import { LoginPage } from "@/components/auth/login-page"
import { Button } from "@/components/ui/button"
import { sessionKey, useSession } from "@/hooks/use-session"
import { SESSION_EXPIRED_EVENT } from "@/services/api"
import type { Session } from "@/types/session"

/** Só mostra o app depois do login. A proteção de verdade fica na API. */
export function AuthGate({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const { data, isPending, isError, refetch } = useSession()

  useEffect(() => {
    const handleExpired = () => {
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== sessionKey[0] })
      queryClient.setQueryData<Session>(sessionKey, (old) => old && { ...old, user: null })
    }
    window.addEventListener(SESSION_EXPIRED_EVENT, handleExpired)
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, handleExpired)
  }, [queryClient])

  if (data?.user) return children
  if (data) return <LoginPage session={data} />

  return (
    <div className="flex min-h-svh flex-col items-center justify-center gap-4 bg-background p-4 text-center">
      {isPending && <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" aria-label="Carregando" />}
      {isError && (
        <>
          <p>Sem conexão com o servidor.</p>
          <Button variant="outline" onClick={() => refetch()}>Tentar novamente</Button>
        </>
      )}
    </div>
  )
}
