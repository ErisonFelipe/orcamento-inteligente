import { CalendarSync, CircleCheck, Download, Landmark, Tag, Trash2, X } from "lucide-react"
import { useState, type FormEvent, type ReactNode } from "react"

import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { useCategories } from "@/hooks/use-categories"
import { useAccounts, useExportTransactions, useUndoableAction } from "@/hooks/use-transactions"
import { transactionsApi } from "@/services/api"
import type { BulkResult } from "@/types/transaction"

type FormPopoverProps = {
  icon: ReactNode
  label: string
  hint: string
  submitLabel: string
  onSubmit: (value: string) => void
  children: ReactNode
}

/** Botão que abre um formulário de um campo só, chamado `value`. */
function FormPopover({ icon, label, hint, submitLabel, onSubmit, children }: FormPopoverProps) {
  const [isOpen, setIsOpen] = useState(false)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsOpen(false)
    onSubmit(String(new FormData(event.currentTarget).get("value")))
  }

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger render={<Button variant="ghost" size="sm" />}>{icon} {label}</PopoverTrigger>
      <PopoverContent side="top">
        <form className="space-y-3" onSubmit={handleSubmit}>
          {children}
          <p className="text-xs text-muted-foreground">{hint}</p>
          <Button type="submit" size="sm" className="w-full">{submitLabel}</Button>
        </form>
      </PopoverContent>
    </Popover>
  )
}

type BulkBarProps = { ids: number[]; onClear: () => void }

/** Ações para as transações selecionadas. Todas podem ser desfeitas pelo aviso. */
export function BulkBar({ ids, onClear }: BulkBarProps) {
  const [isDeleteOpen, setIsDeleteOpen] = useState(false)
  const { data: categories = [] } = useCategories()
  const { data: accounts = [] } = useAccounts()
  const action = useUndoableAction()
  const exportMutation = useExportTransactions()
  const transactions = (count: number) => (count === 1 ? "1 transação" : `${count} transações`)

  function act(run: () => Promise<BulkResult>, done: (count: number) => string, nothing: string) {
    action.mutate({ run, done, nothing }, { onSuccess: onClear })
  }

  function setCategory(category_id: number | null, name: string) {
    act(
      () => transactionsApi.updateMany(ids, { category_id }),
      (count) => `${transactions(count)} em “${name}”`, `Já estavam em “${name}”`,
    )
  }

  return (
    <div
      role="region" aria-label="Ações para as selecionadas"
      className="fixed inset-x-4 bottom-4 z-40 mx-auto flex w-fit max-w-[calc(100%-2rem)] flex-wrap items-center gap-1 rounded-xl border border-border bg-popover p-2 shadow-lg md:left-68"
    >
      <span className="px-2 text-sm font-semibold" aria-live="polite">
        {ids.length === 1 ? "1 selecionada" : `${ids.length} selecionadas`}
      </span>

      <DropdownMenu>
        <DropdownMenuTrigger render={<Button variant="ghost" size="sm" />}><Tag /> Categoria</DropdownMenuTrigger>
        <DropdownMenuContent side="top" className="max-h-72 w-56">
          {categories.map((c) => (
            <DropdownMenuItem key={c.id} onClick={() => setCategory(c.id, c.name)}>
              <span className="size-2.5 rounded-full" style={{ backgroundColor: c.color }} /> {c.name}
            </DropdownMenuItem>
          ))}
          <DropdownMenuItem onClick={() => setCategory(null, "Sem categoria")}>Sem categoria</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <FormPopover
        icon={<Landmark />} label="Conta" submitLabel="Salvar" hint="Deixe em branco para tirar a conta."
        onSubmit={(value) => act(
          () => transactionsApi.updateMany(ids, { account: value.trim() || null }),
          (count) => `Conta alterada em ${transactions(count)}`, "Já estavam com essa conta",
        )}
      >
        <Label htmlFor="bulk-account">Conta ou banco</Label>
        <Input id="bulk-account" name="value" list="bulk-accounts" maxLength={100} placeholder="Ex.: Nubank PJ" autoComplete="off" />
        <datalist id="bulk-accounts">{accounts.map((name) => <option key={name} value={name} />)}</datalist>
      </FormPopover>

      <Button
        variant="ghost" size="sm" title="Traz as previstas para hoje, que é quando o dinheiro saiu ou entrou"
        onClick={() => act(
          () => transactionsApi.payMany(ids),
          (count) => `${transactions(count)} com data de hoje, como ${count === 1 ? "paga" : "pagas"}`,
          "Nenhuma das selecionadas é prevista: elas já contam como pagas",
        )}
      >
        <CircleCheck /> Já paguei
      </Button>

      <FormPopover
        icon={<CalendarSync />} label="Repetir" submitLabel="Repetir"
        hint="Para contas fixas, como aluguel. Parcelas e meses que já têm o mesmo lançamento ficam de fora."
        onSubmit={(value) => act(
          () => transactionsApi.repeatMany(ids, Number(value)),
          (count) => `${transactions(count)} ${count === 1 ? "criada" : "criadas"} nos próximos meses`,
          "Nada a criar: são parcelas ou já estão lançadas nesses meses",
        )}
      >
        <Label htmlFor="bulk-months">Repetir pelos próximos quantos meses?</Label>
        <Input id="bulk-months" name="value" type="number" min={1} max={48} defaultValue={12} required />
      </FormPopover>

      <DropdownMenu>
        <DropdownMenuTrigger render={<Button variant="ghost" size="sm" />}><Download /> Exportar</DropdownMenuTrigger>
        <DropdownMenuContent side="top" className="w-40">
          {(["csv", "ofx"] as const).map((format) => (
            <DropdownMenuItem key={format} onClick={() => exportMutation.mutate({ getIds: async () => ids, format })}>
              {format === "csv" ? "CSV (planilha)" : "OFX (banco)"}
            </DropdownMenuItem>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>

      <Button variant="ghost" size="sm" className="text-destructive hover:text-destructive" onClick={() => setIsDeleteOpen(true)}>
        <Trash2 /> Excluir
      </Button>
      <Button variant="ghost" size="icon-sm" aria-label="Limpar seleção" title="Limpar seleção" onClick={onClear}><X /></Button>

      <AlertDialog open={isDeleteOpen} onOpenChange={setIsDeleteOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Excluir {transactions(ids.length)}?</AlertDialogTitle>
            <AlertDialogDescription>
              Elas deixam de contar no saldo. De parcelas, saem só as que você selecionou.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              variant="destructive"
              onClick={() => {
                setIsDeleteOpen(false)
                act(
                  () => transactionsApi.deleteMany(ids),
                  (count) => `${transactions(count)} ${count === 1 ? "excluída" : "excluídas"}`,
                  "Elas já tinham sido excluídas",
                )
              }}
            >
              Excluir {ids.length}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
