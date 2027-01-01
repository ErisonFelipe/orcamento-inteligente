import { ChevronLeft, ChevronRight, CalendarDays } from "lucide-react"
import { Button } from "@/components/ui/button"

type MonthSelectorProps = {
  month: number // 1 a 12
  year: number
  onChange: (month: number, year: number) => void
  /** Texto no lugar do mês, quando a tela mostra outro período. */
  label?: string
}

const MONTHS = [
  "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
  "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
]

export function MonthSelector({ month, year, onChange, label }: MonthSelectorProps) {
  function handlePrev() {
    if (month === 1) onChange(12, year - 1)
    else onChange(month - 1, year)
  }

  function handleNext() {
    if (month === 12) onChange(1, year + 1)
    else onChange(month + 1, year)
  }

  const today = new Date()
  const offset = (year - today.getFullYear()) * 12 + month - 1 - today.getMonth()
  const status = offset === 0 ? "Em andamento" : offset < 0 ? "Fechado" : "Futuro"

  return (
    <div className="flex flex-wrap items-center justify-end gap-2">
      {(offset !== 0 || label) && (
        <Button
          variant="outline" size="sm"
          onClick={() => onChange(today.getMonth() + 1, today.getFullYear())}
        >
          Mês atual
        </Button>
      )}
      <div className="flex items-center gap-2 bg-muted/50 p-1 rounded-lg border border-border">
        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={handlePrev} aria-label="Mês anterior">
          <ChevronLeft className="h-4 w-4" />
        </Button>

        <div className="flex min-w-[140px] items-center justify-center gap-2 whitespace-nowrap sm:px-2">
          <CalendarDays className="hidden h-4 w-4 sm:block text-muted-foreground" />
          <div className="leading-tight">
            <p className="text-sm font-medium">{label ?? `${MONTHS[month - 1]} ${year}`}</p>
            {!label && <p className="text-xs text-muted-foreground">{status}</p>}
          </div>
        </div>

        <Button variant="ghost" size="icon" className="h-8 w-8" onClick={handleNext} aria-label="Próximo mês">
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>
    </div>
  )
}