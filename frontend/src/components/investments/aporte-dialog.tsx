import { zodResolver } from "@hookform/resolvers/zod"
import { Loader2, Plus, Trash2 } from "lucide-react"
import { useState } from "react"
import { useFieldArray, useForm } from "react-hook-form"
import { toast } from "sonner"
import { z } from "zod"

import { DetailFields, EMPTY_DETAILS, toPayload } from "@/components/investments/detail-fields"
import { RadioOptions } from "@/components/investments/radio-options"
import { Button } from "@/components/ui/button"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useCreateAporte } from "@/hooks/use-investments"
import { evaluateMath } from "@/lib/evaluate-math"
import { formatCurrency, toIsoDate } from "@/lib/format"
import { kindOf, ORIGIN_OPTIONS, type Origin } from "@/lib/investments"

const aporteSchema = z.object({
  date: z.string().min(1, "Data obrigatória"),
  totalAmount: z.string().min(1, "Valor total obrigatório"),
  allocations: z.array(
    z.object({
      name: z.string().min(1, "Nome do ativo obrigatório"),
      type: z.string().min(1, "Tipo obrigatório"),
      amount: z.string().min(1, "Valor obrigatório"),
      details: z.object({ rate: z.string(), liquidity: z.string(), maturity: z.string(), quantity: z.string() }),
    })
  ).min(1, "Adicione pelo menos um ativo"),
})

type AporteFormValues = z.infer<typeof aporteSchema>

const EMPTY_ITEM = { name: "", type: "Ações", amount: "", details: EMPTY_DETAILS }
const toNumber = (text: string) => Number(evaluateMath(text || "0")) || 0

type AporteDialogProps = {
  cash: number
  /** Investir o que já está em caixa não pede uma nova transferência. */
  usesOnlyCash: boolean
  onClose: () => void
}

export function AporteDialog({ cash, usesOnlyCash, onClose }: AporteDialogProps) {
  const [origin, setOrigin] = useState<Origin>("debited")
  const create = useCreateAporte()
  const form = useForm<AporteFormValues>({
    resolver: zodResolver(aporteSchema),
    defaultValues: { date: toIsoDate(), totalAmount: usesOnlyCash ? "0" : "", allocations: [EMPTY_ITEM] },
  })
  const { fields, append, remove } = useFieldArray({ control: form.control, name: "allocations" })

  const watchTotal = toNumber(form.watch("totalAmount"))
  const watchAllocations = form.watch("allocations") || []
  const totalAllocated = watchAllocations.reduce((acc, item) => acc + toNumber(item.amount), 0)

  // Sem dinheiro novo, não há o que descontar da conta.
  const isOnlyCash = form.watch("totalAmount") !== "" && watchTotal === 0
  const totalAvailable = cash + watchTotal
  const remainingCash = Math.round((totalAvailable - totalAllocated) * 100) / 100
  const isOverAllocated = remainingCash < 0

  function onSubmit(values: AporteFormValues) {
    create.mutate({
      date: values.date, amount: evaluateMath(values.totalAmount), origin,
      items: values.allocations.map(({ name, type, amount, details }) => ({
        name, type, amount: evaluateMath(amount), ...toPayload(details),
      })),
    }, {
      onSuccess: () => {
        toast.success(`${formatCurrency(totalAllocated)} investidos`)
        onClose()
      },
      onError: (err) => toast.error(err.message),
    })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[95dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Novo Aporte</DialogTitle>
          <DialogDescription>Quanto você transferiu para investir? Distribua abaixo.</DialogDescription>
        </DialogHeader>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Data do Aporte</Label>
                <Input type="date" {...form.register("date")} />
              </div>
              <div className="space-y-2">
                  <Label>Novo Valor Transferido (R$)</Label>
                  <Input placeholder="Ex: 100" {...form.register("totalAmount", { onBlur: (e) => { const val = e.target.value; if (val) form.setValue("totalAmount", evaluateMath(val), { shouldValidate: true }) } })} />
                </div>
            </div>

              <div className="p-2 bg-muted rounded text-sm flex justify-between">
                <span>Caixa já existente:</span>
                <span className="font-medium">{formatCurrency(cash)}</span>
              </div>

            <div className="space-y-3 mt-4">
              <div className="flex items-center justify-between">
                <Label className="text-sm font-semibold">Distribuição</Label>
                <Button type="button" variant="outline" size="sm" onClick={() => append(EMPTY_ITEM)}>
                  <Plus className="h-3 w-3 mr-1" /> Adicionar Ativo
                </Button>
              </div>
              
              {fields.map((field, index) => (
                <div key={field.id} className="space-y-3 rounded-md border bg-muted/20 p-3">
                <div className="flex gap-2 items-end">
                  <div className="flex-1 space-y-1">
                    <Label className="text-xs">Ativo</Label>
                    <Input placeholder="Ex: PETR4" {...form.register(`allocations.${index}.name`)} />
                  </div>
                  <div className="w-[120px] space-y-1">
                    <Label className="text-xs">Tipo</Label>
                    <Input placeholder="Ex: Ações" maxLength={50} list="investment-types" {...form.register(`allocations.${index}.type`)} />
                  </div>
                  <div className="w-[100px] space-y-1">
                    <Label className="text-xs">Valor (R$)</Label>
                    <Input placeholder="0.00" {...form.register(`allocations.${index}.amount`, { onBlur: (e) => { const val = e.target.value; if (val) form.setValue(`allocations.${index}.amount`, evaluateMath(val), { shouldValidate: true }) } })} />
                  </div>
                  {fields.length > 1 && (
                    <Button type="button" variant="ghost" size="icon" className="text-destructive h-9 w-9 shrink-0" onClick={() => remove(index)}><Trash2 className="h-4 w-4" /></Button>
                  )}
                </div>
                <DetailFields
                  kind={kindOf(watchAllocations[index] ?? field)} value={watchAllocations[index]?.details ?? EMPTY_DETAILS}
                  onChange={(details) => form.setValue(`allocations.${index}.details`, details)}
                />
                </div>
              ))}
            </div>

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

            {!isOnlyCash && (
              <RadioOptions legend="De onde veio o dinheiro?" value={origin} options={ORIGIN_OPTIONS} onChange={setOrigin} />
            )}

            <DialogFooter className="pt-4">
              <Button type="button" variant="outline" onClick={() => onClose()}>Cancelar</Button>
              <Button type="submit" disabled={create.isPending || isOverAllocated}>
                {create.isPending ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null} Salvar
              </Button>
            </DialogFooter>
          </form>
      </DialogContent>
    </Dialog>
  )
}
