import { Check, FileUp } from "lucide-react"
import { Link } from "react-router-dom"

import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"
import type { MonthlySummary } from "@/types/dashboard"

/** Meses completos de que a previsão precisa. */
export const MONTHS_NEEDED = 2

type ForecastStepsProps = { completeMonths: number; months: MonthlySummary[] }

/** O que falta para a previsão aparecer, no lugar dela. */
export function ForecastSteps({ completeMonths, months }: ForecastStepsProps) {
  const today = new Date()
  // Do mês passado para trás: é nessa ordem que o histórico se completa.
  const steps = Array.from({ length: MONTHS_NEEDED }, (_, index) => {
    const date = new Date(today.getFullYear(), today.getMonth() - 1 - index, 1)
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`
    return {
      key,
      name: new Intl.DateTimeFormat("pt-BR", { month: "long" }).format(date),
      year: date.getFullYear(),
      isDone: index < completeMonths,
      hasData: months.some((item) => item.month === key),
    }
  })
  const next = steps.find((step) => !step.isDone)

  return (
    <Card>
      <CardContent>
        <div>
          <h3 className="font-semibold">Próximos meses</h3>
          <p className="text-sm text-muted-foreground">
            Com {MONTHS_NEEDED} meses completos de extrato, o app prevê seu saldo para os próximos 12 meses.
          </p>
        </div>

        <ul className="space-y-2">
          {steps.map((step) => (
            <li key={step.key} className="flex items-center gap-3 text-sm">
              <span
                className={cn(
                  "flex size-6 shrink-0 items-center justify-center rounded-full border",
                  step.isDone ? "border-primary bg-primary text-primary-foreground" : "border-muted-foreground/40",
                )}
              >
                {step.isDone && <Check className="size-4" aria-hidden />}
              </span>
              <span className="flex-1 first-letter:uppercase">{step.name} de {step.year}</span>
              <span className="text-muted-foreground">
                {step.isDone ? "Importado" : step.hasData ? "Incompleto" : "Falta importar"}
              </span>
            </li>
          ))}
        </ul>

        {next && (
          <Link
            to="/import"
            className="inline-flex h-9 items-center gap-2 self-start rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <FileUp className="size-4" aria-hidden /> Importar extrato de {next.name}
          </Link>
        )}
      </CardContent>
    </Card>
  )
}
