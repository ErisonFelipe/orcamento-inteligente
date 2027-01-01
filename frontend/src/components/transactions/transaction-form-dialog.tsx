import { useEffect, useState } from "react"
import { Controller, useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import { Loader2, Sparkles } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { useAccounts, useCreateBulkTransaction, useCreateTransaction, useUpdateTransaction } from "@/hooks/use-transactions"
import { useCategories } from "@/hooks/use-categories"
import { useDebounce } from "@/hooks/use-debounce"
import { transactionsApi } from "@/services/api"
import { addMonths, formatCurrency, formatDate, toIsoDate } from "@/lib/format"
import { toCreatePayload, toUpdatePayload, transactionFormSchema, type TransactionFormValues } from "@/lib/transaction-form-schema"
import type { TransactionRead } from "@/types/transaction"

type TransactionFormDialogProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
  transaction?: TransactionRead | null
}

const emptyValues = (): TransactionFormValues => ({
  description: "",
  amount: "",
  type: "expense",
  category_id: null,
  account: "",
  date: toIsoDate(),
})

function valuesFromTransaction(t: TransactionRead): TransactionFormValues {
  return {
    description: t.description,
    amount: t.amount,
    type: t.type,
    category_id: t.category_id ?? null,
    account: t.account ?? "",
    date: t.date,
  }
}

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

export function TransactionFormDialog({ open, onOpenChange, transaction }: TransactionFormDialogProps) {
  const isEdit = Boolean(transaction)
  const createMutation = useCreateTransaction()
  const createBulkMutation = useCreateBulkTransaction()
  const updateMutation = useUpdateTransaction()
  
  // BLINDAGEM AQUI: Garante que categories sempre será um array
  const { data: rawCategories } = useCategories()
  const categories = Array.isArray(rawCategories) ? rawCategories : []

  const { data: accounts = [] } = useAccounts()

  const isSubmitting = createMutation.isPending || updateMutation.isPending || createBulkMutation.isPending

  // Estados separados para Despesa e Receita
  const [expenseInstallments, setExpenseInstallments] = useState("1")
  const [incomeInstallments, setIncomeInstallments] = useState("1")

  const [isPredicting, setIsPredicting] = useState(false)
  const [aiSuggested, setAiSuggested] = useState<number | null>(null)

  const form = useForm<TransactionFormValues>({
    resolver: zodResolver(transactionFormSchema),
    mode: "onBlur",
    defaultValues: transaction ? valuesFromTransaction(transaction) : emptyValues(),
  })

  const description = form.watch("description")
  const type = form.watch("type")
  const amount = form.watch("amount")
  const debouncedDescription = useDebounce(description, 800)

  useEffect(() => {
    if (open) {
      form.reset(transaction ? valuesFromTransaction(transaction) : emptyValues())
      setAiSuggested(null)
      setExpenseInstallments("1")
      setIncomeInstallments("1")
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, transaction])

  useEffect(() => {
    if (!open || isEdit || debouncedDescription.length < 3 || form.formState.dirtyFields.category_id) return
    async function getPrediction() {
      setIsPredicting(true)
      try {
        const res = await transactionsApi.predictCategory(debouncedDescription)
        if (res.category_id) {
          form.setValue("category_id", res.category_id, { shouldValidate: true })
          setAiSuggested(res.category_id)
        }
      } catch (err) {} finally { setIsPredicting(false) }
    }
    getPrediction()
  }, [debouncedDescription, open, isEdit, form])

  async function onSubmit(values: TransactionFormValues) {
    const calculatedAmount = evaluateMath(values.amount)
    const finalValues = { ...values, amount: calculatedAmount }
    
    const repetitions = type === "expense" ? Number(expenseInstallments) || 1 : Number(incomeInstallments) || 1

    try {
      if (transaction) {
        await updateMutation.mutateAsync({ id: transaction.id, payload: toUpdatePayload(finalValues) })
        toast.success("Transação atualizada", { description: finalValues.description })
      } else if (repetitions > 1) {
        const basePayload = toCreatePayload(finalValues)
        const totalValue = Number(basePayload.amount)
        const isExpense = type === "expense"

        const valuePerItem = isExpense 
          ? Number((totalValue / repetitions).toFixed(2))
          : totalValue

        const items = Array.from({ length: repetitions }).map((_, index) => {
          let finalItemAmount = valuePerItem

          if (isExpense && index === repetitions - 1) {
            const sumOfPrevious = valuePerItem * (repetitions - 1)
            finalItemAmount = Number((totalValue - sumOfPrevious).toFixed(2))
          }

          return {
            ...basePayload,
            amount: finalItemAmount.toFixed(2),
            date: addMonths(basePayload.date, index),
            description: isExpense 
              ? `${finalValues.description} (${index + 1}/${repetitions})`
              : `${finalValues.description} (${index + 1}/${repetitions})`
          }
        })

        await createBulkMutation.mutateAsync({ items })
        toast.success(`${repetitions} transações criadas`, { description: finalValues.description })
      } else {
        await createMutation.mutateAsync(toCreatePayload(finalValues))
        toast.success("Transação criada", {
          description: finalValues.date > toIsoDate()
            ? `Entra no saldo em ${formatDate(finalValues.date)}.`
            : finalValues.description,
        })
      }
      onOpenChange(false)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao salvar transação")
    }
  }

  const calculatedPreviewAmount = Number(evaluateMath(amount)) || 0
  const isExpense = type === "expense"
  const currentRepetitions = isExpense ? (Number(expenseInstallments) || 1) : (Number(incomeInstallments) || 1)
  
  const displayAmount = isExpense 
    ? calculatedPreviewAmount / currentRepetitions 
    : calculatedPreviewAmount

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{isEdit ? "Editar transação" : "Nova transação"}</DialogTitle>
          <DialogDescription>
            {isEdit ? "Altere os campos que precisar." : "Preencha os dados para registrar."}
          </DialogDescription>
        </DialogHeader>

        <form id="transaction-form" onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          
          <div className="space-y-2">
            <Label htmlFor="type">Tipo</Label>
            <Controller
              control={form.control}
              name="type"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger id="type"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="expense">Despesa</SelectItem>
                    <SelectItem value="income">Receita</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Descrição</Label>
            <Input id="description" placeholder="Ex.: Salário / Empréstimo" autoComplete="off" {...form.register("description")} />
            {form.formState.errors.description && <p className="text-xs text-destructive">{form.formState.errors.description.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="amount">
                {isExpense && currentRepetitions > 1 ? "Valor Total (R$)" : "Valor (R$)"}
              </Label>
              <Input 
                id="amount" 
                type="text" 
                placeholder="Ex: 1600 * 2" 
                autoComplete="off"
                {...form.register("amount", {
                  onBlur: (e) => {
                    const val = e.target.value
                    if (val) {
                      const calculated = evaluateMath(val)
                      if (calculated !== val) {
                        form.setValue("amount", calculated, { shouldValidate: true })
                      }
                    }
                  }
                })} 
              />
              {form.formState.errors.amount && <p className="text-xs text-destructive">{form.formState.errors.amount.message}</p>}
            </div>

            <div className="space-y-2">
              <Label htmlFor="date">Data (1ª)</Label>
              <Input id="date" type="date" {...form.register("date")} />
              {form.formState.errors.date && <p className="text-xs text-destructive">{form.formState.errors.date.message}</p>}
            </div>
          </div>

          {/* CAMPO EXCLUSIVO PARA DESPESA */}
          {!isEdit && isExpense && (
            <div className="space-y-2 p-3 bg-muted/50 rounded-lg border border-border">
              <Label htmlFor="expense_installments" className="text-sm font-semibold">
                Parcelar em quantas vezes?
              </Label>
              <div className="flex items-center gap-2">
                <Input
                  id="expense_installments"
                  type="number"
                  min={1}
                  max={48}
                  className="w-24"
                  value={expenseInstallments}
                  onChange={(e) => setExpenseInstallments(e.target.value)}
                  onBlur={() => {
                    const num = Number(expenseInstallments)
                    if (isNaN(num) || num < 1) setExpenseInstallments("1")
                    else if (num > 48) setExpenseInstallments("48")
                  }}
                />
                <span className="text-sm text-muted-foreground">parcelas</span>
              </div>
              {currentRepetitions > 1 && (
                <p className="text-xs text-primary mt-1">
                  Serão criadas {currentRepetitions} parcelas de {formatCurrency(displayAmount.toFixed(2))}.
                </p>
              )}
            </div>
          )}

          {/* CAMPO EXCLUSIVO PARA RECEITA */}
          {!isEdit && !isExpense && (
            <div className="space-y-2 p-3 bg-muted/50 rounded-lg border border-border">
              <Label htmlFor="income_installments" className="text-sm font-semibold">
                Repetir por quantos meses?
              </Label>
              <div className="flex items-center gap-2">
                <Input
                  id="income_installments"
                  type="number"
                  min={1}
                  max={48}
                  className="w-24"
                  value={incomeInstallments}
                  onChange={(e) => setIncomeInstallments(e.target.value)}
                  onBlur={() => {
                    const num = Number(incomeInstallments)
                    if (isNaN(num) || num < 1) setIncomeInstallments("1")
                    else if (num > 48) setIncomeInstallments("48")
                  }}
                />
                <span className="text-sm text-muted-foreground">meses</span>
              </div>
              {currentRepetitions > 1 && (
                <p className="text-xs text-primary mt-1">
                  Serão criadas {currentRepetitions} receitas de {formatCurrency(displayAmount.toFixed(2))}.
                </p>
              )}
            </div>
          )}

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label htmlFor="category_id">Categoria</Label>
              {isPredicting && (
                <span className="text-xs text-insight flex items-center gap-1 animate-pulse">
                  <Sparkles className="h-3 w-3" /> Pensando...
                </span>
              )}
              {!isPredicting && aiSuggested && (
                <span className="text-xs text-insight flex items-center gap-1">
                  <Sparkles className="h-3 w-3" /> Sugerido pela IA
                </span>
              )}
            </div>
            <Controller
              control={form.control}
              name="category_id"
              render={({ field }) => (
                <Select value={field.value ? String(field.value) : "none"} onValueChange={(val) => { field.onChange(val === "none" ? null : Number(val)); setAiSuggested(null) }}>
                  <SelectTrigger><SelectValue placeholder="Selecione uma categoria" /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">Sem categoria</SelectItem>
                    {categories.map((cat) => (
                      <SelectItem key={cat.id} value={String(cat.id)}>
                        <div className="flex items-center gap-2">
                          <div className="h-3 w-3 rounded-full" style={{ backgroundColor: cat.color }} />
                          {cat.name}
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="account">Conta ou banco (opcional)</Label>
            <Input id="account" list="account-options" placeholder="Ex.: Nubank" autoComplete="off" {...form.register("account")} />
            <datalist id="account-options">
              {accounts.map((name) => <option key={name} value={name} />)}
            </datalist>
            {form.formState.errors.account && <p className="text-xs text-destructive">{form.formState.errors.account.message}</p>}
          </div>
        </form>

        <DialogFooter className="flex flex-col-reverse sm:flex-row sm:justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => onOpenChange(false)} disabled={isSubmitting}>
            Cancelar
          </Button>
          <Button type="submit" form="transaction-form" disabled={isSubmitting} className="gap-2">
            {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
            {isSubmitting ? "Salvando..." : isEdit ? "Salvar alterações" : "Criar"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}