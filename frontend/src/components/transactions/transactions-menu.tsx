import { Download, Ellipsis, FileUp, Trash2 } from "lucide-react"
import { useState } from "react"
import { useNavigate } from "react-router-dom"

import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useExportTransactions, useTransactions, useUndoableAction } from "@/hooks/use-transactions"
import { transactionsApi } from "@/services/api"
import type { TransactionFilters } from "@/types/transaction"

const CONFIRMATION = "EXCLUIR"

function DeleteAllDialog({ isOpen, onOpenChange }: { isOpen: boolean; onOpenChange: (open: boolean) => void }) {
  const [text, setText] = useState("")
  const { data } = useTransactions({ limit: 1 })
  const action = useUndoableAction()

  function handleOpenChange(open: boolean) {
    setText("")
    onOpenChange(open)
  }

  return (
    <AlertDialog open={isOpen} onOpenChange={handleOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Excluir o histórico inteiro?</AlertDialogTitle>
          <AlertDialogDescription>
            Isto apaga <strong>{data ? `as ${data.total} transações` : "as transações"} de todos os meses</strong>, não só as
            que estão na tela. Investimentos e categorias ficam. Para excluir só algumas, selecione-as na lista.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <div className="space-y-2">
          <Label htmlFor="confirm-delete-all">Para confirmar, digite {CONFIRMATION}</Label>
          <Input id="confirm-delete-all" autoComplete="off" value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancelar</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive" disabled={text.trim() !== CONFIRMATION}
            onClick={() => {
              handleOpenChange(false)
              action.mutate({
                run: () => transactionsApi.clearAll(),
                done: (count) => (count === 1 ? "1 transação excluída" : `${count} transações excluídas`),
                nothing: "Não havia transações para excluir",
              })
            }}
          >
            Excluir tudo
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}

/** Menu "mais opções": exportar o que está filtrado e, bem longe de um clique distraído, apagar tudo. */
export function TransactionsMenu({ filters }: { filters: TransactionFilters }) {
  const [isDeleteOpen, setIsDeleteOpen] = useState(false)
  const exportMutation = useExportTransactions()
  const navigate = useNavigate()
  const getIds = () => transactionsApi.getIds(filters)

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger render={<Button variant="outline" size="icon" aria-label="Mais opções" title="Mais opções" />}>
          <Ellipsis />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-64">
          <DropdownMenuItem className="lg:hidden" onClick={() => navigate("/import")}>
            <FileUp /> Importar extrato
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => exportMutation.mutate({ getIds, format: "csv" })}>
            <Download /> Exportar esta lista em CSV
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => exportMutation.mutate({ getIds, format: "ofx" })}>
            <Download /> Exportar esta lista em OFX
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem variant="destructive" onClick={() => setIsDeleteOpen(true)}>
            <Trash2 /> Excluir o histórico inteiro…
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <DeleteAllDialog isOpen={isDeleteOpen} onOpenChange={setIsDeleteOpen} />
    </>
  )
}
