import { ChevronsUpDown, LogOut, Settings } from "lucide-react"
import { useNavigate } from "react-router-dom"

import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { useLogout, useSession } from "@/hooks/use-session"

/** Quem está conectado, no rodapé do menu. O e-mail inteiro aparece ao clicar. */
export function ProfileMenu({ onNavigate }: { onNavigate?: () => void }) {
  const { data: session } = useSession()
  const logout = useLogout()
  const navigate = useNavigate()
  const user = session?.user
  if (!user) return null

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        title={user.email}
        className="flex w-full items-center gap-3 rounded-lg p-2 text-left hover:bg-accent"
      >
        <span
          className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-sm font-semibold text-primary"
          aria-hidden
        >
          {user.name.charAt(0).toUpperCase()}
        </span>
        <span className="min-w-0 flex-1 leading-snug">
          <span className="block truncate text-sm font-medium">{user.name}</span>
          <span className="block truncate text-xs text-muted-foreground">{user.email}</span>
        </span>
        <ChevronsUpDown className="size-4 shrink-0 text-muted-foreground" aria-hidden />
      </DropdownMenuTrigger>
      <DropdownMenuContent side="top">
        <p className="px-2 py-1.5 text-xs break-all text-muted-foreground">{user.email}</p>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => { navigate("/settings"); onNavigate?.() }}>
          <Settings /> Configurações
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => logout.mutate()} disabled={logout.isPending}>
          <LogOut /> Sair
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
