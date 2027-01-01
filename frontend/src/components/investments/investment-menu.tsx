import { Banknote, Ellipsis, History, Pencil, Plus, RefreshCw, Sprout, Trash2, type LucideIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import type { InvestmentRead, MoveKind } from "@/types/investment"

export type InvestmentAction = MoveKind | "value" | "edit" | "history" | "delete"

const ACTIONS: { action: InvestmentAction; label: string; icon: LucideIcon }[] = [
  { action: "contribution", label: "Aportar mais", icon: Plus },
  { action: "withdrawal", label: "Resgatar / Vender", icon: Banknote },
  { action: "income", label: "Registrar rendimento / provento", icon: Sprout },
  { action: "value", label: "Atualizar valor", icon: RefreshCw },
  { action: "edit", label: "Editar posição", icon: Pencil },
  { action: "history", label: "Ver histórico", icon: History },
]

type InvestmentMenuProps = {
  investment: InvestmentRead
  onAction: (action: InvestmentAction, investment: InvestmentRead) => void
}

export function InvestmentMenu({ investment, onAction }: InvestmentMenuProps) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        render={<Button variant="ghost" size="icon" aria-label={`Ações de ${investment.name}`} title="Mais ações" />}
      >
        <Ellipsis />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64">
        {ACTIONS.map(({ action, label, icon: Icon }) => (
          <DropdownMenuItem key={action} onClick={() => onAction(action, investment)}><Icon /> {label}</DropdownMenuItem>
        ))}
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive" onClick={() => onAction("delete", investment)}>
          <Trash2 /> Excluir…
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
