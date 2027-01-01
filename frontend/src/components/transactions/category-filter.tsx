import { Check, ChevronDown, EyeOff, Search } from "lucide-react"
import { useState } from "react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { useCategories } from "@/hooks/use-categories"
import { cn } from "@/lib/utils"
import type { FilterChanges } from "@/lib/transaction-filters"
import type { TransactionFilters } from "@/types/transaction"

const UNCATEGORIZED = { name: "Sem categoria", color: "#94a3b8" }

const plain = (text: string) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()

type CategoryFilterProps = { filters: TransactionFilters; onChange: (changes: FilterChanges) => void }

/** Lista com busca: clicar no nome mostra só as escolhidas; no olho, esconde a categoria. */
export function CategoryFilter({ filters, onChange }: CategoryFilterProps) {
  const [search, setSearch] = useState("")
  const { data: categories = [] } = useCategories()
  const shown = filters.category ?? []
  const hidden = filters.category_not ?? []
  const options = [...categories, UNCATEGORIZED].filter((c) => plain(c.name).includes(plain(search.trim())))

  function toggle(name: string, from: string[], other: string[]) {
    const next = from.includes(name) ? from.filter((n) => n !== name) : [...from, name]
    return [next, other.filter((n) => n !== name)]
  }

  function toggleShown(name: string) {
    const [category, category_not] = toggle(name, shown, hidden)
    onChange({ category, category_not })
  }

  function toggleHidden(name: string) {
    const [category_not, category] = toggle(name, hidden, shown)
    onChange({ category, category_not })
  }

  const count = shown.length + hidden.length
  return (
    <Popover onOpenChange={() => setSearch("")}>
      <PopoverTrigger render={<Button variant="outline" />}>
        Categorias{count > 0 && ` (${count})`} <ChevronDown />
      </PopoverTrigger>
      <PopoverContent className="p-2">
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
          <Input
            aria-label="Buscar categoria" placeholder="Buscar categoria" className="pl-9"
            value={search} onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && options.length > 0) toggleShown(options[0].name)
            }}
          />
        </div>
        <ul className="mt-2 max-h-64 overflow-y-auto">
          {options.map(({ name, color }) => {
            const isShown = shown.includes(name)
            const isHidden = hidden.includes(name)
            return (
              <li key={name} className="flex items-center rounded-md hover:bg-accent/50">
                <button
                  type="button" aria-pressed={isShown} onClick={() => toggleShown(name)}
                  className="flex min-w-0 flex-1 items-center gap-2 rounded-md px-2 py-1.5 text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
                >
                  <span className="size-2.5 shrink-0 rounded-full" style={{ backgroundColor: color }} />
                  <span className={cn("truncate", isHidden && "text-muted-foreground line-through")}>{name}</span>
                  {isShown && <Check className="ml-auto size-4 shrink-0 text-primary" />}
                </button>
                <Button
                  variant="ghost" size="icon-xs" aria-pressed={isHidden} onClick={() => toggleHidden(name)}
                  className={isHidden ? "text-destructive" : "text-muted-foreground"}
                  title={`Esconder ${name}`} aria-label={`Esconder ${name}`}
                >
                  <EyeOff />
                </Button>
              </li>
            )
          })}
          {options.length === 0 && <li className="p-2 text-muted-foreground">Nenhuma categoria com esse nome.</li>}
        </ul>
      </PopoverContent>
    </Popover>
  )
}
