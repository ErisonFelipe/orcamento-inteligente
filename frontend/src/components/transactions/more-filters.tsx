import { SlidersHorizontal } from "lucide-react"
import type { ReactNode } from "react"

import { Button } from "@/components/ui/button"
import { DebouncedInput } from "@/components/ui/debounced-input"
import { Pills } from "@/components/ui/pills"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { useAccounts } from "@/hooks/use-transactions"
import { NO_ACCOUNT, PAYMENTS, type FilterChanges } from "@/lib/transaction-filters"
import { cn } from "@/lib/utils"
import type { TransactionFilters } from "@/types/transaction"

/** "1.234,5" ou "1234.5" -> "1234.5". Texto que não é valor não filtra. */
function toAmount(text: string): string | undefined {
  const plain = text.includes(",") ? text.replace(/\./g, "").replace(",", ".") : text
  return /^\d+(\.\d+)?$/.test(plain.trim()) ? plain.trim() : undefined
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="space-y-2">
      <p className="text-xs font-medium text-muted-foreground">{title}</p>
      {children}
    </div>
  )
}

type ChoicesProps = { options: [value: string, label: string][]; selected: string[]; onChange: (selected: string[]) => void }

function Choices({ options, selected, onChange }: ChoicesProps) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map(([value, label]) => {
        const isOn = selected.includes(value)
        return (
          <button
            key={value} type="button" aria-pressed={isOn}
            onClick={() => onChange(isOn ? selected.filter((v) => v !== value) : [...selected, value])}
            className={cn(
              "rounded-full border px-2.5 py-1 text-xs font-medium outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
              isOn ? "border-primary bg-primary/10 text-primary" : "border-border hover:bg-muted",
            )}
          >
            {label}
          </button>
        )
      })}
    </div>
  )
}

type MoreFiltersProps = { filters: TransactionFilters; onChange: (changes: FilterChanges) => void }

export function MoreFilters({ filters, onChange }: MoreFiltersProps) {
  const { data: accounts = [] } = useAccounts()

  return (
    <Popover>
      <PopoverTrigger render={<Button variant="outline" />}>
        <SlidersHorizontal /> Mais filtros
      </PopoverTrigger>
      <PopoverContent align="end" className="w-80 space-y-4">
        <Section title="Situação">
          <Pills
            label="Situação" value={filters.status ?? "all"}
            options={[["all", "Todas"], ["paid", "Efetivadas"], ["planned", "Previstas"]]}
            onChange={(value) => onChange({ status: value === "all" ? undefined : value })}
          />
        </Section>
        <Section title="Valor (R$)">
          <div className="flex items-center gap-2">
            {(["amount_min", "amount_max"] as const).map((key) => (
              <DebouncedInput
                key={key} inputMode="decimal"
                placeholder={key === "amount_min" ? "Acima de" : "Até"}
                aria-label={key === "amount_min" ? "Valor mínimo" : "Valor máximo"}
                value={filters[key]?.replace(".", ",") ?? ""}
                onChange={(text) => onChange({ [key]: toAmount(text) })}
              />
            ))}
          </div>
        </Section>
        <Section title="Conta ou banco">
          {accounts.length > 0 ? (
            <Choices
              options={[...accounts.map((name): [string, string] => [name, name]), ["", NO_ACCOUNT]]}
              selected={filters.account ?? []} onChange={(account) => onChange({ account })}
            />
          ) : (
            <p className="text-xs text-muted-foreground">
              Nenhuma transação tem conta ainda. Os próximos extratos já vêm com ela. Para as atuais, selecione-as na
              lista e use “Conta”.
            </p>
          )}
        </Section>
        <Section title="Forma de pagamento">
          <Choices
            options={Object.entries(PAYMENTS)} selected={filters.payment ?? []}
            onChange={(payment) => onChange({ payment })}
          />
          <p className="text-xs text-muted-foreground">Lida da descrição que vem no extrato do banco.</p>
        </Section>
      </PopoverContent>
    </Popover>
  )
}
