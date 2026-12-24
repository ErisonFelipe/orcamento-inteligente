import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, XAxis, YAxis } from "recharts"

import { Card, CardContent } from "@/components/ui/card"
import {
  ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig,
} from "@/components/ui/chart"
import { formatCurrency } from "@/lib/format"
import type { MonthlySummary, ProjectionResponse } from "@/types/dashboard"

const compact = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 })

function monthLabel(month: string): string {
  const [year, number] = month.split("-").map(Number)
  const name = new Intl.DateTimeFormat("pt-BR", { month: "short" }).format(new Date(year, number - 1, 1))
  return `${name.replace(".", "")}/${String(year).slice(2)}`
}

const historyConfig = {
  income: { label: "Entrou", color: "var(--income)" },
  expense: { label: "Saiu", color: "var(--expense)" },
} satisfies ChartConfig

export function HistoryChart({ months }: { months: MonthlySummary[] }) {
  // Parcelas e salários futuros já lançados não são história.
  const today = new Date()
  const current = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`
  const data = months.filter((item) => item.month <= current).slice(-6).map((item) => ({
    month: monthLabel(item.month), income: Number(item.income), expense: Number(item.expense),
  }))
  if (data.length < 2) return null

  return (
    <Card>
      <CardContent>
        <h2 className="mb-4 font-semibold">Mês a mês</h2>
        <ChartContainer config={historyConfig} className="h-56 w-full">
          <BarChart data={data} barGap={2} margin={{ left: 0, right: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="month" tickLine={false} axisLine={false} tickMargin={8} />
            <YAxis tickLine={false} axisLine={false} width={56} tickFormatter={(value) => compact.format(value)} />
            <ChartTooltip cursor={false} content={<ChartTooltipContent indicator="dashed" />} />
            <ChartLegend content={<ChartLegendContent />} />
            <Bar dataKey="income" fill="var(--color-income)" radius={[4, 4, 0, 0]} maxBarSize={32} isAnimationActive={false} />
            <Bar dataKey="expense" fill="var(--color-expense)" radius={[4, 4, 0, 0]} maxBarSize={32} isAnimationActive={false} />
          </BarChart>
        </ChartContainer>
      </CardContent>
    </Card>
  )
}

const projectionConfig = { balance: { label: "Saldo previsto", color: "var(--primary)" } } satisfies ChartConfig

export function FutureCard({ projection }: { projection: ProjectionResponse }) {
  const months = projection.history_months
  if (months < 2) {
    return (
      <Card>
        <CardContent>
          <h2 className="font-semibold">Próximos meses</h2>
          <p className="text-sm text-muted-foreground">
            Ainda não dá para prever: o app tem {months === 1 ? "só 1 mês completo" : "menos de 1 mês completo"} de
            histórico. Com extratos de pelo menos 2 meses completos de todas as contas, a previsão aparece aqui.
          </p>
        </CardContent>
      </Card>
    )
  }

  const last = Number(projection.projection[projection.projection.length - 1]?.projected_balance ?? 0)
  const net = Number(projection.average_monthly_net)
  const firstNegative = projection.projection.find((item) => Number(item.projected_balance) < 0)
  const data = projection.projection.map((item) => ({
    month: monthLabel(item.month), balance: Number(item.projected_balance),
  }))

  return (
    <Card>
      <CardContent>
        <h2 className="font-semibold">Se nada mudar</h2>
        <p className="mb-4 text-sm text-muted-foreground">
          Em média, {net >= 0 ? "sobram" : "faltam"} {formatCurrency(Math.abs(net))} por mês. Em 12 meses, o saldo
          seria de <strong className="text-foreground">{formatCurrency(last)}</strong>
          {firstNegative && Number(projection.current_balance) >= 0 && `, negativo a partir de ${monthLabel(firstNegative.month)}`}.
        </p>
        <ChartContainer config={projectionConfig} className="h-56 w-full">
          <LineChart data={data} margin={{ left: 0, right: 12, top: 8 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="month" tickLine={false} axisLine={false} tickMargin={8} />
            <YAxis tickLine={false} axisLine={false} width={56} tickFormatter={(value) => compact.format(value)} />
            <ChartTooltip content={<ChartTooltipContent indicator="line" />} />
            <ReferenceLine y={0} stroke="var(--muted-foreground)" />
            <Line type="monotone" dataKey="balance" stroke="var(--color-balance)" strokeWidth={2} dot={false} isAnimationActive={false} activeDot={{ r: 5 }} />
          </LineChart>
        </ChartContainer>
      </CardContent>
    </Card>
  )
}
