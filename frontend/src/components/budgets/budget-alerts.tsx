import { Target } from "lucide-react"
import { Link } from "react-router-dom"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useBudgets } from "@/hooks/use-budgets"
import { budgetMessage } from "@/lib/budget"

export function BudgetAlerts({ month, year }: { month: number; year: number }) {
  const { data } = useBudgets(month, year)
  const alerts = (data?.items ?? []).filter(
    (item) => item.status === "exceeded" || item.status === "warning",
  )

  if (alerts.length === 0) return null

  return (
    <Card className="border-destructive/20 shadow-sm">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-2 text-destructive">
            <Target className="h-5 w-5" /> Alertas do Orçamento
          </span>
          <Link to="/budgets" className="text-sm font-medium text-primary hover:underline">
            Ver orçamento
          </Link>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <ul className="space-y-2">
          {alerts.map((item) => (
            <li key={item.category_id} className="flex flex-wrap items-center justify-between gap-x-4 text-sm">
              <span className="flex items-center gap-2 font-medium">
                <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.category_color }} />
                {item.category_name}
              </span>
              <span className={item.status === "exceeded" ? "text-destructive" : "text-muted-foreground"}>
                {budgetMessage(item)}
              </span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
