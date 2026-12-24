import { LogOut } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useLogout, useSession } from "@/hooks/use-session"

export function SettingsPage() {
  const { data: session } = useSession()
  const logout = useLogout()

  if (!session?.login_required) {
    return (
      <p className="text-muted-foreground">
        O login está desligado neste computador. Para ligar, defina APP_PASSWORD no arquivo .env da API.
      </p>
    )
  }

  return (
    <Card>
      <CardContent>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-semibold">Sessão</h2>
            <p className="text-sm text-muted-foreground">
              Este aparelho fica conectado por 30 dias. Saia se ele não for seu.
            </p>
          </div>
          <Button
            variant="outline" disabled={logout.isPending}
            onClick={() => logout.mutate(undefined, { onError: () => toast.error("Erro ao sair. Tente de novo.") })}
          >
            <LogOut className="h-4 w-4" /> Sair
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
