import { useState, type FormEvent } from "react"
import { Wallet } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useLogin } from "@/hooks/use-session"

export function LoginForm() {
  const [password, setPassword] = useState("")
  const login = useLogin()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    login.mutate(password)
  }

  return (
    <main className="flex min-h-svh items-center justify-center bg-background p-4">
      <Card className="w-full max-w-sm">
        <CardContent>
          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <Wallet className="h-5 w-5" />
            </div>
            <h1 className="text-lg font-semibold">Orçamento Inteligente</h1>
          </div>
          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Ajuda o gerenciador de senhas a salvar e preencher. */}
            <input type="text" name="username" autoComplete="username" value="orcamento" readOnly hidden />
            <div className="space-y-2">
              <Label htmlFor="password">Senha</Label>
              <Input
                id="password" type="password" autoComplete="current-password" required autoFocus
                aria-invalid={login.isError} aria-describedby={login.isError ? "login-error" : undefined}
                value={password} onChange={(e) => setPassword(e.target.value)}
              />
              {login.isError && (
                <p id="login-error" role="alert" className="text-sm text-destructive">
                  {login.error instanceof Error ? login.error.message : "Erro ao entrar."}
                </p>
              )}
            </div>
            <Button type="submit" className="w-full" disabled={login.isPending}>
              {login.isPending ? "Entrando..." : "Entrar"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </main>
  )
}
