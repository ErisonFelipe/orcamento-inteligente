import { Search, X } from "lucide-react"

import { CategoryFilter } from "@/components/transactions/category-filter"
import { MoreFilters } from "@/components/transactions/more-filters"
import { Button } from "@/components/ui/button"
import { DebouncedInput } from "@/components/ui/debounced-input"
import { Pills } from "@/components/ui/pills"
import type { ActiveFilter, FilterChanges } from "@/lib/transaction-filters"
import type { TransactionFilters } from "@/types/transaction"

type TransactionsFiltersProps = {
  filters: TransactionFilters
  active: ActiveFilter[]
  onChange: (changes: FilterChanges) => void
  onClear: () => void
}

export function TransactionsFilters({ filters, active, onChange, onClear }: TransactionsFiltersProps) {
  return (
    <div className="space-y-3 rounded-lg border border-border bg-card p-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-52 flex-1">
          <Search className="absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <DebouncedInput
            type="search" aria-label="Buscar na descrição" placeholder="Buscar: Nubank, aluguel…" className="pl-9"
            value={filters.q ?? ""} onChange={(q) => onChange({ q: q.trim() || undefined })}
          />
        </div>
        <Pills
          label="Tipo" value={filters.type ?? "all"} className="w-full sm:w-auto"
          options={[["all", "Todas"], ["income", "Receitas"], ["expense", "Despesas"]]}
          onChange={(value) => onChange({ type: value === "all" ? undefined : value })}
        />
        <CategoryFilter filters={filters} onChange={onChange} />
        <MoreFilters filters={filters} onChange={onChange} />
      </div>

      {active.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          {active.map(({ key, label, remove }) => (
            <button
              key={key} type="button" onClick={() => onChange(remove)} aria-label={`Tirar o filtro ${label}`}
              className="inline-flex max-w-full items-center gap-1 rounded-full bg-primary/10 py-1 pr-2 pl-3 text-xs font-medium text-primary outline-none hover:bg-primary/20 focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              <span className="truncate">{label}</span> <X className="size-3 shrink-0" />
            </button>
          ))}
          <Button variant="outline" size="sm" className="border-primary/40 text-primary" onClick={onClear}>
            <X /> Limpar filtros
          </Button>
        </div>
      )}
    </div>
  )
}
