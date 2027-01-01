import { useState } from "react"
import { Plus, TrendingUp, Trash2, Loader2 } from "lucide-react"
import { toast } from "sonner"
import { useForm, useFieldArray } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { z } from "zod"
import { InvestmentActions } from "@/components/investments/investment-actions"
import { InvestmentStatus } from "@/components/investments/investment-status"
import { InvestmentsSummary } from "@/components/investments/investments-summary"
import { formatCurrency, toIsoDate } from "@/lib/format"
import { CASH_NAME, currentValue, isCash, movedFromAccount, originOf, type Origin } from "@/lib/investments"
import type { InvestmentCreate, InvestmentRead } from "@/types/investment"
import { investmentsApi } from "@/services/api"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog"
import {
  useInvestments, useCreateBulkInvestment, useUpdateInvestment, useDeleteInvestment,
} from "@/hooks/use-investments"

function evaluateMath(expression: string): string {
  try {
    const sanitized = expression.replace(/[^0-9+\-*/().\s]/g, '')
    if (!sanitized) return expression
    // eslint-disable-next-line no-new-func
    const result = new Function(`return ${sanitized}`)()
    if (typeof result === 'number' && !isNaN(result) && isFinite(result)) {
      return result.toFixed(2)
    }
  } catch (error) {}
  return expression
}

/** Divide um valor na proporção dos pesos, sem perder centavos. */
function splitProportionally(total: number, weights: number[]): string[] {
  const sum = weights.reduce((acc, weight) => acc + weight, 0)
  let previous = 0
  let accumulated = 0
  return weights.map((weight) => {
    accumulated += weight
    const cents = Math.round((total * 100 * accumulated) / sum)
    const part = ((cents - previous) / 100).toFixed(2)
    previous = cents
    return part
  })
}

const investmentSchema = z.object({
  date: z.string().min(1, "Data obrigatória"),
  totalAmount: z.string().min(1, "Valor total obrigatório"),
  allocations: z.array(
    z.object({
      name: z.string().min(1, "Nome do ativo obrigatório"),
      type: z.string().min(1, "Tipo obrigatório"),
      amount: z.string().min(1, "Valor obrigatório"),
    })
  ).min(1, "Adicione pelo menos um ativo"),
})

const ORIGIN_OPTIONS: { value: Origin; label: string; hint: string }[] = [
  { value: "debited", label: "Já saiu da minha conta", hint: "Desconta do saldo em conta agora." },
  { value: "pending", label: "Ainda vai sair da minha conta", hint: "Fica aguardando até você dar baixa." },
  { value: "owned", label: "Eu já tinha antes de usar o app", hint: "Não mexe no saldo em conta." },
]

type InvestmentFormValues = z.infer<typeof investmentSchema>

export function InvestmentsPage() {
  const { data, isLoading, isError } = useInvestments()
  const createBulkMutation = useCreateBulkInvestment()
  const updateMutation = useUpdateInvestment()
  const deleteMutation = useDeleteInvestment()

  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)

  const [origin, setOrigin] = useState<Origin>("debited")

  const [isBalanceDialogOpen, setIsBalanceDialogOpen] = useState(false)
  const [editingBalanceId, setEditingBalanceId] = useState<number | null>(null)
  const [newBalance, setNewBalance] = useState("")

  // BLINDAGEM: Garante que items é um array
  const items = Array.isArray(data?.items) ? data.items : []

  const cashItems = items.filter(isCash)
  const assets = items.filter((inv) => !isCash(inv))
  const currentCash = cashItems.reduce((acc, inv) => acc + currentValue(inv), 0)

  const form = useForm<InvestmentFormValues>({
    resolver: zodResolver(investmentSchema),
    defaultValues: { 
      date: toIsoDate(), 
      totalAmount: "",
      allocations: [{ name: "", type: "Ações", amount: "" }]
    },
  })

  const { fields, append, remove } = useFieldArray({ control: form.control, name: "allocations" })

  const watchTotal = Number(evaluateMath(form.watch("totalAmount") || "0")) || 0
  const watchAllocations = form.watch("allocations") || []
  
  const totalAllocated = watchAllocations.reduce((acc, curr) => {
    return acc + (Number(evaluateMath(curr.amount || "0")) || 0)
  }, 0)

  // Sem dinheiro novo, não há o que descontar da conta.
  const isOnlyCash = !editingId && form.watch("totalAmount") !== "" && watchTotal === 0

  const totalAvailable = currentCash + watchTotal
  const remainingCash = totalAvailable - totalAllocated
  const isOverAllocated = remainingCash < -0.01

  /** Investir o que já está em caixa não pede uma nova transferência. */
  function openCreate(totalAmount = "") {
    setEditingId(null)
    setOrigin("debited")
    form.reset({ date: toIsoDate(), totalAmount, allocations: [{ name: "", type: "Ações", amount: "" }] })
    setIsDialogOpen(true)
  }

  function openEdit(inv: InvestmentRead) {
    setEditingId(inv.id)
    setOrigin(originOf(inv))
    form.reset({ date: inv.date, totalAmount: inv.amount, allocations: [{ name: inv.name, type: inv.type, amount: inv.amount }] })
    setIsDialogOpen(true)
  }

  function openBalanceEdit(inv: InvestmentRead) {
    setEditingBalanceId(inv.id)
    setNewBalance(inv.current_value || inv.amount)
    setIsBalanceDialogOpen(true)
  }

  async function handleSaveBalance() {
    if (!editingBalanceId) return
    try {
      await updateMutation.mutateAsync({ id: editingBalanceId, payload: { current_value: Number(newBalance).toFixed(2) } })
      toast.success("Saldo do ativo atualizado!")
      setIsBalanceDialogOpen(false)
    } catch (err) {
      toast.error("Erro ao atualizar saldo")
    }
  }

  async function onSubmit(values: InvestmentFormValues) {
    if (isOverAllocated) {
      toast.error("A soma das alocações é maior que o valor disponível.")
      return
    }

    try {
      if (editingId) {
        const amount = evaluateMath(values.allocations[0].amount)
        const original = items.find((inv) => inv.id === editingId)
        if (!original) return
        await updateMutation.mutateAsync({ 
          id: editingId, 
          payload: { name: values.allocations[0].name, type: values.allocations[0].type, amount, date: values.date, ...movedFromAccount(original, Number(amount), origin) } 
        })
        toast.success("Investimento atualizado")
      } else {
        // O caixa que já estava na corretora não sai da conta outra vez.
        const transferred = cashItems.reduce((acc, inv) => acc + Number(inv.from_account), 0)
          + (origin === "debited" ? watchTotal : 0)
        const pending = cashItems.reduce((acc, inv) => acc + Number(inv.pending_debit), 0)
          + (origin === "pending" ? watchTotal : 0)
        const leftover = remainingCash > 0.01 ? remainingCash : 0
        // A sobra guarda a origem do dinheiro; o restante vai para os ativos comprados.
        const leftoverTransferred = Math.min(leftover, transferred)
        const leftoverPending = Math.min(leftover - leftoverTransferred, pending)
        const weights = values.allocations.map((alloc) => Number(evaluateMath(alloc.amount)))
        const shares = splitProportionally(transferred - leftoverTransferred, weights)
        const pendingShares = splitProportionally(pending - leftoverPending, weights)
        const itemsToCreate: InvestmentCreate[] = values.allocations.map((alloc, index) => ({
          name: alloc.name, type: alloc.type, amount: evaluateMath(alloc.amount), date: values.date,
          from_account: shares[index], pending_debit: pendingShares[index],
        }))

        if (leftover > 0) {
          itemsToCreate.push({
            name: CASH_NAME, type: "Caixa", amount: leftover.toFixed(2), date: values.date,
            from_account: leftoverTransferred.toFixed(2), pending_debit: leftoverPending.toFixed(2),
          })
        }

        if (cashItems.length > 0) {
          await Promise.all(cashItems.map(inv => investmentsApi.delete(inv.id)))
        }

        await createBulkMutation.mutateAsync({ items: itemsToCreate })
        toast.success(`${formatCurrency(totalAllocated)} investidos`)
      }
      setIsDialogOpen(false)
    } catch (err) {
      toast.error("Erro ao salvar investimento")
    }
  }

  function handleDelete(id: number) {
    if (confirm("Excluir este investimento? O que saiu da conta para ele volta para o saldo.")) {
      deleteMutation.mutate(id, {
        onSuccess: () => toast.success("Investimento excluído"),
        onError: () => toast.error("Erro ao excluir"),
      })
    }
  }

  const actionsFor = (inv: InvestmentRead) => (
    <InvestmentActions
      name={inv.name} onUpdateValue={() => openBalanceEdit(inv)} onEdit={() => openEdit(inv)}
      onDelete={() => handleDelete(inv.id)}
    />
  )

  if (isLoading) return <div className="p-8 text-center text-muted-foreground">Carregando investimentos...</div>
  if (isError) return <div className="p-8 text-center text-destructive">Erro ao carregar os investimentos. Verifique se o backend está rodando.</div>

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">Meus Investimentos</h2>
          <p className="text-sm text-muted-foreground">O que você aplicou e o que está parado esperando virar investimento.</p>
        </div>
        <Button onClick={() => openCreate()} className="gap-2"><Plus className="h-4 w-4" /> Novo Aporte</Button>
      </div>

      {items.length > 0 && (
        <InvestmentsSummary assets={assets} cashItems={cashItems} onInvest={() => openCreate("0")} actionsFor={actionsFor} />
      )}

      {items.length === 0 ? (
        <div className="text-center py-12 border border-dashed rounded-lg">
          <TrendingUp className="h-10 w-10 text-muted-foreground mx-auto mb-2 opacity-50" />
          <p className="text-muted-foreground">Nenhum investimento registrado.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {assets.map((inv) => {
            const value = currentValue(inv)
            const aporte = Number(inv.amount)
            const profit = value - aporte
            const profitPercentage = aporte > 0 ? (profit / aporte) * 100 : 0

            return (
              <div key={inv.id} className="flex flex-col sm:flex-row sm:items-center justify-between p-4 border rounded-lg bg-card group gap-4">
                <div>
                  <p className="font-medium">{inv.name}</p>
                  <InvestmentStatus investment={inv} />
                </div>
                
                <div className="flex items-center gap-6">
                  <div className="text-right">
                    <p className="text-xs text-muted-foreground">Valor Atual</p>
                    <p className="font-semibold text-primary">{formatCurrency(value.toString())}</p>
                    {profit !== 0 && (
                      <p className={`text-xs ${profit > 0 ? 'text-income' : 'text-expense'}`}>
                        {profit > 0 ? '+' : ''}{formatCurrency(profit.toString())} ({profitPercentage.toFixed(1).replace(".", ",")}%)
                      </p>
                    )}
                  </div>

                  {actionsFor(inv)}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* MODAIS (Mantidos) */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-h-[95dvh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{editingId ? "Editar Investimento" : "Novo Aporte"}</DialogTitle>
            <DialogDescription>{editingId ? "Altere os dados do ativo." : "Quanto você transferiu para investir? Distribua abaixo."}</DialogDescription>
          </DialogHeader>
          
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Data do Aporte</Label>
                <Input type="date" {...form.register("date")} />
              </div>
              {!editingId && (
                <div className="space-y-2">
                  <Label>Novo Valor Transferido (R$)</Label>
                  <Input placeholder="Ex: 100" {...form.register("totalAmount", { onBlur: (e) => { const val = e.target.value; if (val) form.setValue("totalAmount", evaluateMath(val), { shouldValidate: true }) } })} />
                </div>
              )}
            </div>

            {!editingId && (
              <div className="p-2 bg-muted rounded text-sm flex justify-between">
                <span>Caixa já existente:</span>
                <span className="font-medium">{formatCurrency(currentCash.toFixed(2))}</span>
              </div>
            )}

            <div className="space-y-3 mt-4">
              <div className="flex items-center justify-between">
                <Label className="text-sm font-semibold">Distribuição</Label>
                {!editingId && (
                  <Button type="button" variant="outline" size="sm" onClick={() => append({ name: "", type: "Ações", amount: "" })}>
                    <Plus className="h-3 w-3 mr-1" /> Adicionar Ativo
                  </Button>
                )}
              </div>
              
              {fields.map((field, index) => (
                <div key={field.id} className="flex gap-2 items-end p-3 border rounded-md bg-muted/20">
                  <div className="flex-1 space-y-1">
                    <Label className="text-xs">Ativo</Label>
                    <Input placeholder="Ex: PETR4" {...form.register(`allocations.${index}.name`)} />
                  </div>
                  <div className="w-[120px] space-y-1">
                    <Label className="text-xs">Tipo</Label>
                    <Input placeholder="Ex: Ações" {...form.register(`allocations.${index}.type`)} />
                  </div>
                  <div className="w-[100px] space-y-1">
                    <Label className="text-xs">Valor (R$)</Label>
                    <Input placeholder="0.00" {...form.register(`allocations.${index}.amount`, { onBlur: (e) => { const val = e.target.value; if (val) form.setValue(`allocations.${index}.amount`, evaluateMath(val), { shouldValidate: true }) } })} />
                  </div>
                  {fields.length > 1 && (
                    <Button type="button" variant="ghost" size="icon" className="text-destructive h-9 w-9 shrink-0" onClick={() => remove(index)}><Trash2 className="h-4 w-4" /></Button>
                  )}
                </div>
              ))}
            </div>

            {!editingId && (
              <div className={`p-3 rounded-md text-sm ${isOverAllocated ? 'bg-destructive/10 text-destructive' : 'bg-primary/10 text-primary'}`}>
                <div className="flex justify-between font-medium">
                  <span>Total Disponível:</span>
                  <span>{formatCurrency(totalAvailable.toFixed(2))}</span>
                </div>
                <div className="flex justify-between font-medium mt-1">
                  <span>Total alocado agora:</span>
                  <span>{formatCurrency(totalAllocated.toFixed(2))}</span>
                </div>
                
                {remainingCash > 0 ? (
                  <div className="flex justify-between mt-1 pt-1 border-t border-primary/20">
                    <span>Nova sobra para Caixa:</span>
                    <span className="font-bold">{formatCurrency(remainingCash.toFixed(2))}</span>
                  </div>
                ) : remainingCash < 0 ? (
                  <div className="flex justify-between mt-1 pt-1 border-t border-destructive/20 font-bold">
                    <span>Atenção: Valores excedem o disponível!</span>
                    <span>{formatCurrency(Math.abs(remainingCash).toFixed(2))}</span>
                  </div>
                ) : null}
              </div>
            )}

            {!isOnlyCash && <fieldset className="space-y-2 text-sm">
              <legend className="mb-2 font-medium">De onde veio o dinheiro?</legend>
              {ORIGIN_OPTIONS.map((option) => (
                <label key={option.value} className="flex items-start gap-3">
                  <input
                    type="radio" name="origin" className="mt-0.5 h-4 w-4 accent-primary"
                    checked={origin === option.value} onChange={() => setOrigin(option.value)}
                  />
                  <span>
                    {option.label}
                    <span className="block text-muted-foreground">{option.hint}</span>
                  </span>
                </label>
              ))}
            </fieldset>}

            <DialogFooter className="pt-4">
              <Button type="button" variant="outline" onClick={() => setIsDialogOpen(false)}>Cancelar</Button>
              <Button type="submit" disabled={createBulkMutation.isPending || updateMutation.isPending || isOverAllocated}>
                {createBulkMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null} Salvar
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <Dialog open={isBalanceDialogOpen} onOpenChange={setIsBalanceDialogOpen}>
        <DialogContent className="sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>Atualizar Valor do Ativo</DialogTitle>
            <DialogDescription>Insira o valor de mercado atual. O aporte original não muda.</DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Novo Valor (R$)</Label>
              <Input type="number" step="0.01" value={newBalance} onChange={(e) => setNewBalance(e.target.value)} />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setIsBalanceDialogOpen(false)}>Cancelar</Button>
            <Button onClick={handleSaveBalance} disabled={updateMutation.isPending}>Salvar</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
