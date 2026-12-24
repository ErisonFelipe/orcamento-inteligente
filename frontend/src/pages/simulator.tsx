import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react"
import { Plus, X } from "lucide-react"
import { toast } from "sonner"

import { SimulationResult } from "@/components/simulator/simulation-result"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useCategories } from "@/hooks/use-categories"
import { useCutSuggestions, useSimulation } from "@/hooks/use-simulations"
import { formatCurrency } from "@/lib/format"
import type { CategoryCut } from "@/types/simulation"

const HORIZONS = [12, 24, 36, 60]

const EMPTY_PURCHASE = {
  price: "", down_payment: "", installments: "", monthly_interest: "", monthly_cost: "",
}

export function SimulatorPage() {
  const [months, setMonths] = useState(12)
  const [income, setIncome] = useState("")
  const [cuts, setCuts] = useState<CategoryCut[]>([])
  const [purchase, setPurchase] = useState(EMPTY_PURCHASE)

  const { data: categories = [] } = useCategories()
  const { data: suggestions = [] } = useCutSuggestions()
  const simulation = useSimulation()

  // No celular o resultado fica abaixo do formulário, fora da tela.
  const resultRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (simulation.data) resultRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" })
  }, [simulation.data])

  const available = categories.filter((c) => !cuts.some((cut) => cut.category_id === c.id))
  const hasPurchase = Number(purchase.price) > 0

  function run(nextCuts: CategoryCut[] = cuts) {
    if (hasPurchase && Number(purchase.down_payment) > Number(purchase.price)) {
      toast.error("A entrada não pode ser maior que o preço.")
      return
    }
    simulation.mutate(
      {
        months,
        income: income === "" ? null : income,
        cuts: nextCuts,
        purchase: hasPurchase
          ? {
              price: purchase.price,
              down_payment: purchase.down_payment || "0",
              installments: Number(purchase.installments) || 1,
              monthly_interest: purchase.monthly_interest || "0",
              monthly_cost: purchase.monthly_cost || "0",
            }
          : null,
      },
      { onError: (err) => toast.error(err instanceof Error ? err.message : "Erro ao simular") },
    )
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    run()
  }

  function setCut(categoryId: number, percent: string) {
    const exists = cuts.some((cut) => cut.category_id === categoryId)
    const next = exists
      ? cuts.map((cut) => (cut.category_id === categoryId ? { ...cut, percent } : cut))
      : [...cuts, { category_id: categoryId, percent }]
    setCuts(next)
    return next
  }

  function reset() {
    setIncome("")
    setCuts([])
    setPurchase(EMPTY_PURCHASE)
    simulation.reset()
  }

  const purchaseField = (field: keyof typeof EMPTY_PURCHASE) => ({
    value: purchase[field],
    onChange: (value: string) => setPurchase({ ...purchase, [field]: value }),
  })

  return (
    <div className="space-y-6">
      {suggestions.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Onde cortar rende mais</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-border">
            {suggestions.map((item) => (
              <div key={item.category_id} className="flex items-center justify-between gap-4 py-3 first:pt-0 last:pb-0">
                <p className="text-sm">
                  Cortar {item.percent}% de <strong>{item.category_name}</strong> economiza{" "}
                  <strong>{formatCurrency(item.yearly_savings)}</strong> em 12 meses.
                  <span className="block text-xs text-muted-foreground">
                    Média atual: {formatCurrency(item.monthly_average)} por mês
                  </span>
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => run(setCut(item.category_id, String(item.percent)))}
                >
                  Simular
                </Button>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <Card>
          <CardHeader>
            <CardTitle>E se...</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              <Section title="eu cortasse gastos?">
                {cuts.map((cut) => {
                  const name = categories.find((c) => c.id === cut.category_id)?.name ?? ""
                  return (
                    <div key={cut.category_id} className="flex items-center gap-2">
                      <Label htmlFor={`cut-${cut.category_id}`} className="min-w-0 flex-1 truncate">{name}</Label>
                      <Input
                        id={`cut-${cut.category_id}`}
                        type="number" min="1" max="100" step="1" required
                        className="w-20"
                        value={cut.percent}
                        onChange={(e) => setCut(cut.category_id, e.target.value)}
                      />
                      <span className="text-sm text-muted-foreground">%</span>
                      <Button
                        type="button" variant="ghost" size="icon" aria-label={`Remover ${name}`}
                        onClick={() => setCuts(cuts.filter((c) => c.category_id !== cut.category_id))}
                      >
                        <X className="h-4 w-4" />
                      </Button>
                    </div>
                  )
                })}
                <div className="flex flex-wrap gap-2">
                  {available.map((category) => (
                    <Button
                      key={category.id} type="button" variant="outline" size="sm"
                      onClick={() => setCut(category.id, "10")}
                    >
                      <Plus className="h-3 w-3" /> {category.name}
                    </Button>
                  ))}
                </div>
              </Section>

              <Section title="eu comprasse ou financiasse algo?">
                <div className="grid gap-3 sm:grid-cols-2">
                  <NumberField id="price" label="Preço (R$)" {...purchaseField("price")} />
                  <NumberField id="down-payment" label="Entrada (R$)" {...purchaseField("down_payment")} />
                  <NumberField id="installments" label="Parcelas" step="1" max="480" {...purchaseField("installments")} />
                  <NumberField id="interest" label="Juros ao mês (%)" max="30" {...purchaseField("monthly_interest")} />
                </div>
                <NumberField id="monthly-cost" label="Gasto mensal extra (seguro, combustível...)" {...purchaseField("monthly_cost")} />
                <p className="text-xs text-muted-foreground">
                  A entrada sai no próximo mês, e a primeira parcela, no seguinte.
                </p>
              </Section>

              <Section title="minha renda mudasse?">
                <NumberField id="income" label="Nova renda mensal (R$)" value={income} onChange={setIncome} />
              </Section>

              <fieldset>
                <legend className="mb-2 text-sm font-medium">Período</legend>
                <div className="flex flex-wrap gap-2">
                  {HORIZONS.map((value) => (
                    <Button
                      key={value} type="button" size="sm"
                      variant={months === value ? "default" : "outline"}
                      aria-pressed={months === value}
                      onClick={() => setMonths(value)}
                    >
                      {value} meses
                    </Button>
                  ))}
                </div>
              </fieldset>

              <div className="flex gap-2">
                <Button type="submit" disabled={simulation.isPending}>
                  {simulation.isPending ? "Calculando..." : "Simular"}
                </Button>
                <Button type="button" variant="outline" onClick={reset}>Limpar</Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {simulation.data ? (
          <div ref={resultRef} className="min-w-0">
            <SimulationResult result={simulation.data} />
          </div>
        ) : (
          <div className="rounded-lg border border-dashed p-12 text-center text-sm text-muted-foreground">
            Preencha uma ou mais perguntas e simule. Nada é gravado nas suas transações.
          </div>
        )}
      </div>
    </div>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="space-y-3">
      <legend className="mb-2 text-sm font-semibold">{title}</legend>
      {children}
    </fieldset>
  )
}

type NumberFieldProps = {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  step?: string
  max?: string
}

function NumberField({ id, label, value, onChange, step = "0.01", max }: NumberFieldProps) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id} type="number" min={step === "1" ? "1" : "0"} step={step} max={max}
        value={value} onChange={(e) => onChange(e.target.value)}
      />
    </div>
  )
}
