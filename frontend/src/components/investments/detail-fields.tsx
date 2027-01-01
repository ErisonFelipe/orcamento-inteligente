import { useId } from "react"

import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { parseMath } from "@/lib/evaluate-math"
import type { InvestmentKind } from "@/lib/investments"
import type { InvestmentDetails } from "@/types/investment"

export type Details = { rate: string; liquidity: string; maturity: string; quantity: string }

export const EMPTY_DETAILS: Details = { rate: "", liquidity: "", maturity: "", quantity: "" }

export function toDetails({ rate, liquidity, maturity, quantity }: InvestmentDetails): Details {
  return {
    rate: rate ?? "", liquidity: liquidity ?? "", maturity: maturity ?? "",
    quantity: quantity ? String(Number(quantity)).replace(".", ",") : "",
  }
}

export function toPayload(details: Details): InvestmentDetails {
  const quantity = parseMath(details.quantity)
  return {
    rate: details.rate.trim() || null,
    liquidity: (details.liquidity || null) as InvestmentDetails["liquidity"],
    maturity: details.maturity || null,
    quantity: quantity ? quantity.toFixed(8) : null,
  }
}

type DetailFieldsProps = { kind: InvestmentKind | "cash"; value: Details; onChange: (value: Details) => void }

/** Os campos que fazem sentido para a classe do investimento. Todos são opcionais. */
export function DetailFields({ kind, value, onChange }: DetailFieldsProps) {
  const id = useId()
  const set = (field: keyof Details) => (event: { target: { value: string } }) =>
    onChange({ ...value, [field]: event.target.value })

  if (kind === "other") return null
  if (kind === "units") {
    return (
      <div className="space-y-1">
        <Label htmlFor={`${id}-quantity`} className="text-xs">Quantidade de ações ou cotas</Label>
        <Input id={`${id}-quantity`} inputMode="decimal" placeholder="Ex: 10" value={value.quantity} onChange={set("quantity")} />
      </div>
    )
  }
  return (
    <div className="grid gap-2 sm:grid-cols-3">
      <div className="space-y-1">
        <Label htmlFor={`${id}-rate`} className="text-xs">{kind === "cash" ? "Rende quanto?" : "Taxa ou indexador"}</Label>
        <Input id={`${id}-rate`} maxLength={60} placeholder="Ex: 104% do CDI" value={value.rate} onChange={set("rate")} />
      </div>
      {kind === "fixed" && (
        <>
          <div className="space-y-1">
            <Label htmlFor={`${id}-liquidity`} className="text-xs">Liquidez</Label>
            <select
              id={`${id}-liquidity`} value={value.liquidity} onChange={set("liquidity")}
              className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              <option value="">Não informada</option>
              <option value="daily">Diária</option>
              <option value="maturity">No vencimento</option>
            </select>
          </div>
          <div className="space-y-1">
            <Label htmlFor={`${id}-maturity`} className="text-xs">Vencimento</Label>
            <Input id={`${id}-maturity`} type="date" value={value.maturity} onChange={set("maturity")} />
          </div>
        </>
      )}
    </div>
  )
}
