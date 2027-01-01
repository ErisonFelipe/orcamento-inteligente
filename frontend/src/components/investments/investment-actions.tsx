import { Pencil, Trash2 } from "lucide-react"

import { Button } from "@/components/ui/button"

type InvestmentActionsProps = {
  name: string
  onUpdateValue: () => void
  onEdit: () => void
  onDelete: () => void
}

export function InvestmentActions({ name, onUpdateValue, onEdit, onDelete }: InvestmentActionsProps) {
  return (
    <div className="flex shrink-0 gap-1">
      <Button variant="outline" size="sm" className="h-8 text-xs" onClick={onUpdateValue}>Atualizar</Button>
      <Button variant="ghost" size="icon" className="h-8 w-8" onClick={onEdit} aria-label={`Editar ${name}`} title="Editar">
        <Pencil className="h-4 w-4" />
      </Button>
      <Button
        variant="ghost" size="icon" className="h-8 w-8 text-destructive" onClick={onDelete}
        aria-label={`Excluir ${name}`} title="Excluir"
      >
        <Trash2 className="h-4 w-4" />
      </Button>
    </div>
  )
}
