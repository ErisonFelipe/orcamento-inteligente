import { AlertTriangle } from "lucide-react"
import { CartesianGrid, Line, LineChart, ReferenceLine, XAxis, YAxis } from "recharts"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import {
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart"
import { formatCurrency } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { SimulationResponse } from "@/types/simulation"

const config = {
  current: { label: "Como está", color: "var(--muted-foreground)" },
  simulated: { label: "Simulação", color: "var(--insight)" },
} satisfies ChartConfig

const compactCurrency = new Intl.NumberFormat("pt-BR", {
  style: "currency", currency: "BRL", notation: "compact", maximumFractionDigits: 1,
})

function monthLabel(value: string) {
  const [year, month] = value.split("-").map(Number)
  const name = new Date(year, month - 1, 1).toLocaleDateString("pt-BR", { month: "short" })
  return `${name.replace(".", "")}/${String(year).slice(2)}`
}

export function SimulationResult({ result }: { result: SimulationResponse }) {
  const last = result.months[result.months.length - 1]
  const difference = Number(result.final_difference)
  const data = result.months.map((item) => ({
    month: monthLabel(item.month),
    current: Number(item.current_balance),
    simulated: Number(item.simulated_balance),
  }))

  return (
    <Card>
      <CardHeader>
        <CardTitle>Saldo previsto em {monthLabel(last.month)}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        <div>
          <p className="text-3xl font-bold">{formatCurrency(last.simulated_balance)}</p>
          <p className="text-sm text-muted-foreground">
            {difference === 0
              ? "Igual à previsão atual."
              : `${formatCurrency(Math.abs(difference))} a ${difference > 0 ? "mais" : "menos"} que a previsão atual, de ${formatCurrency(last.current_balance)}.`}
          </p>
        </div>

        {result.first_negative_month && (
          <p className="flex items-start gap-2 rounded-lg border border-destructive/20 bg-destructive/5 p-3 text-sm">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
            <span>
              O saldo fica negativo em {monthLabel(result.first_negative_month)}. O pior mês é{" "}
              {monthLabel(result.lowest_balance_month)}, com {formatCurrency(result.lowest_balance)}.
            </span>
          </p>
        )}

        <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
          {Number(result.cuts_savings) > 0 && (
            <Detail label="Economia com os cortes" value={result.cuts_savings} />
          )}
          {result.installment_amount !== null && (
            <Detail label="Valor da parcela" value={result.installment_amount} />
          )}
          {Number(result.total_interest) > 0 && (
            <Detail label="Total de juros" value={result.total_interest ?? "0"} />
          )}
        </dl>

        <ChartContainer config={config} className="aspect-auto h-[280px] w-full">
          <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="month" tickLine={false} axisLine={false} tickMargin={8} minTickGap={24} />
            <YAxis tickLine={false} axisLine={false} width={72} tickFormatter={(value) => compactCurrency.format(value)} />
            <ReferenceLine y={0} stroke="var(--muted-foreground)" strokeOpacity={0.5} />
            <ChartTooltip
              content={
                <ChartTooltipContent
                  formatter={(value, name) => (
                    <span className="flex w-full justify-between gap-4">
                      <span className="text-muted-foreground">{config[name as keyof typeof config].label}</span>
                      <span className="font-medium">{formatCurrency(Number(value))}</span>
                    </span>
                  )}
                />
              }
            />
            <ChartLegend content={<ChartLegendContent />} />
            <Line dataKey="current" stroke="var(--color-current)" strokeWidth={2} strokeDasharray="5 4" dot={false} activeDot={{ r: 4 }} />
            <Line dataKey="simulated" stroke="var(--color-simulated)" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
          </LineChart>
        </ChartContainer>

        <details>
          <summary className="cursor-pointer text-sm font-medium">Ver mês a mês</summary>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-muted-foreground">
                <tr className="border-b border-border">
                  <th className="py-2 text-left font-medium">Mês</th>
                  <th className="py-2 text-right font-medium">Como está</th>
                  <th className="py-2 text-right font-medium">Simulação</th>
                </tr>
              </thead>
              <tbody>
                {result.months.map((item) => (
                  <tr key={item.month} className="border-b border-border last:border-0">
                    <td className="py-2">{monthLabel(item.month)}</td>
                    <td className="py-2 text-right">{formatCurrency(item.current_balance)}</td>
                    <td className={cn("py-2 text-right", Number(item.simulated_balance) < 0 && "text-destructive")}>
                      {formatCurrency(item.simulated_balance)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </CardContent>
    </Card>
  )
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4 border-b border-border pb-2">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="font-medium">{formatCurrency(value)}</dd>
    </div>
  )
}
