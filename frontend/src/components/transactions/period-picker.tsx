import { ChevronDown } from "lucide-react"
import { useState } from "react"

import { MonthSelector } from "@/components/layout/month-selector"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { toIsoDate } from "@/lib/format"
import { lastDays, monthRange, periodLabel, wholeMonth, type FilterChanges } from "@/lib/transaction-filters"
import type { TransactionFilters } from "@/types/transaction"

type PeriodPickerProps = { filters: TransactionFilters; onChange: (changes: FilterChanges) => void }

/** Único lugar que define o período: setas para o mês, ou o menu para o resto. */
export function PeriodPicker({ filters, onChange }: PeriodPickerProps) {
  const [isOpen, setIsOpen] = useState(false)
  const whole = wholeMonth(filters)
  const [year, month] = (filters.date_to ?? filters.date_from ?? toIsoDate()).split("-").map(Number)
  const today = new Date()
  const previous = new Date(today.getFullYear(), today.getMonth() - 1, 1)

  function setRange(range: { date_from?: string; date_to?: string }) {
    onChange({
      date_from: range.date_from, date_to: range.date_to,
      period: range.date_from || range.date_to ? undefined : "all",
    })
  }

  const shortcuts: [string, { date_from?: string; date_to?: string }][] = [
    ["Este mês", monthRange(today.getMonth() + 1, today.getFullYear())],
    ["Mês passado", monthRange(previous.getMonth() + 1, previous.getFullYear())],
    ["Últimos 90 dias", lastDays(90)],
    ["Todo o período", {}],
  ]

  return (
    <div className="flex flex-wrap items-center gap-2">
      <MonthSelector
        month={whole?.month ?? month} year={whole?.year ?? year}
        onChange={(m, y) => setRange(monthRange(m, y))}
        label={whole ? undefined : periodLabel(filters)}
      />
      <Popover open={isOpen} onOpenChange={setIsOpen}>
        <PopoverTrigger render={<Button variant="outline" />}>
          Outro período <ChevronDown />
        </PopoverTrigger>
        <PopoverContent className="space-y-4">
          <div className="grid grid-cols-2 gap-2">
            {shortcuts.map(([label, range]) => (
              <Button key={label} variant="outline" size="sm" onClick={() => { setRange(range); setIsOpen(false) }}>
                {label}
              </Button>
            ))}
          </div>
          <div className="space-y-2 border-t border-border pt-4">
            <p className="font-medium">Personalizado</p>
            {(["date_from", "date_to"] as const).map((key) => (
              <div key={key} className="flex items-center gap-2">
                <Label htmlFor={`period-${key}`} className="w-8">{key === "date_from" ? "De" : "Até"}</Label>
                <Input
                  id={`period-${key}`} type="date" value={filters[key] ?? ""}
                  onChange={(e) => setRange({
                    date_from: filters.date_from, date_to: filters.date_to, [key]: e.target.value || undefined,
                  })}
                />
              </div>
            ))}
          </div>
        </PopoverContent>
      </Popover>
    </div>
  )
}
