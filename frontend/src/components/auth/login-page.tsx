import { useState, type ComponentProps, type FormEvent } from "react"
import { Eye, EyeOff, Wallet } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useLogin, useRegister } from "@/hooks/use-session"
import type { Session } from "@/types/session"

const MIN_PASSWORD = 10

function Field({ id, label, hint, ...props }: ComponentProps<typeof Input> & { id: string; label: string; hint?: string }) {
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <Input id={id} name={id} required aria-describedby={hint && `${id}-hint`} {...props} />
      {hint && <p id={`${id}-hint`} className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  )
}

function PasswordField({ isNew }: { isNew: boolean }) {
  const [visible, setVisible] = useState(false)
  const Icon = visible ? EyeOff : Eye

  return (
    <div className="space-y-2">
      <Label htmlFor="password">Senha</Label>
      <div className="relative">
        <Input
          id="password" name="password" type={visible ? "text" : "password"} required className="pr-10"
          autoComplete={isNew ? "new-password" : "current-password"} minLength={isNew ? MIN_PASSWORD : undefined}
          aria-describedby={isNew ? "password-hint" : undefined}
        />
        <button
          type="button" onClick={() => setVisible(!visible)} aria-label={visible ? "Ocultar senha" : "Mostrar senha"}
          className="absolute inset-y-0 right-0 flex w-10 items-center justify-center rounded-md text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
        >
          <Icon className="h-4 w-4" />
        </button>
      </div>
      {isNew && (
        <p id="password-hint" className="text-xs text-muted-foreground">Pelo menos {MIN_PASSWORD} caracteres.</p>
      )}
    </div>
  )
}

/** Entrar ou criar conta. No primeiro acesso, já abre no cadastro. */
export function LoginPage({ session }: { session: Session }) {
  const [isRegistering, setIsRegistering] = useState(session.first_access)
  const login = useLogin()
  const register = useRegister()
  const { isPending, error } = isRegistering ? register : login

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const text = (name: string) => String(form.get(name) ?? "")
    const credentials = { email: text("email"), password: text("password") }
    if (isRegistering) register.mutate({ ...credentials, name: text("name"), code: text("code") })
    else login.mutate(credentials)
  }

  function switchMode() {
    login.reset()
    register.reset()
    setIsRegistering(!isRegistering)
  }

  return (
    <main className="flex min-h-svh flex-col items-center justify-center gap-6 bg-muted/40 p-4">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <Wallet className="h-5 w-5" />
        </div>
        <span className="text-lg font-semibold">Orçamento Inteligente</span>
      </div>
      <Card className="w-full max-w-sm">
        <CardContent className="space-y-6">
          <div className="space-y-1">
            <h1 className="text-xl font-semibold">{isRegistering ? "Criar conta" : "Entrar"}</h1>
            <p className="text-sm text-muted-foreground">
              {isRegistering ? "Só você vê os dados da sua conta." : "Use o e-mail e a senha da sua conta."}
            </p>
          </div>
          <form key={String(isRegistering)} onSubmit={handleSubmit} className="space-y-4">
            {isRegistering && <Field id="name" label="Nome" autoComplete="name" maxLength={100} autoFocus />}
            <Field id="email" label="E-mail" type="email" autoComplete="username" autoFocus={!isRegistering} />
            <PasswordField isNew={isRegistering} />
            {isRegistering && session.code_required && (
              <Field
                id="code" label="Código de cadastro" type="password" autoComplete="off"
                hint="É o APP_PASSWORD do arquivo .env. Quem instalou o app tem o código."
              />
            )}
            {error && <p role="alert" className="text-sm text-destructive">{error.message}</p>}
            <Button type="submit" className="w-full" disabled={isPending}>
              {isPending ? "Aguarde..." : isRegistering ? "Criar conta" : "Entrar"}
            </Button>
          </form>
          <p className="text-center text-sm text-muted-foreground">
            {isRegistering ? "Já tem conta?" : "Ainda não tem conta?"}{" "}
            <button type="button" onClick={switchMode} className="font-medium text-primary hover:underline">
              {isRegistering ? "Entrar" : "Criar conta"}
            </button>
          </p>
        </CardContent>
      </Card>
    </main>
  )
}
