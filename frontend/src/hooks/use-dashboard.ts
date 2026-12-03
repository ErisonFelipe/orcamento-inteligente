import { useQuery, useMutation } from "@tanstack/react-query"
import { dashboardApi } from "@/services/api"

export const dashboardKeys = {
  all: ["dashboard"] as const,
  summary: (month?: number, year?: number) => [...dashboardKeys.all, "summary", month, year] as const,
  wealth: (year: number) => [...dashboardKeys.all, "wealth", year] as const,
  cashflow: (months: number) => [...dashboardKeys.all, "cashflow", months] as const,
  projection: () => [...dashboardKeys.all, "projection"] as const,
  recurring: () => [...dashboardKeys.all, "recurring"] as const,
  insights: (month: number, year: number) => [...dashboardKeys.all, "insights", month, year] as const,
  expenseIncreases: (month: number, year: number) => [...dashboardKeys.all, "expense-increases", month, year] as const,
}

export function useDashboardSummary(month?: number, year?: number) {
  return useQuery({
    queryKey: dashboardKeys.summary(month, year),
    queryFn: () => dashboardApi.getSummary(month, year),
  })
}

export function useWealthSummary(year: number) {
  return useQuery({
    queryKey: dashboardKeys.wealth(year),
    queryFn: () => dashboardApi.getWealth(year),
  })
}

export function useCashflowForecast(months: number = 6) {
  return useQuery({
    queryKey: dashboardKeys.cashflow(months),
    queryFn: () => dashboardApi.getCashflow(months),
  })
}

export function useFinancialProjection() {
  return useQuery({
    queryKey: dashboardKeys.projection(),
    queryFn: () => dashboardApi.getProjection(),
  })
}

export function useRecurringExpenses() {
  return useQuery({
    queryKey: dashboardKeys.recurring(),
    queryFn: () => dashboardApi.getRecurringExpenses(),
  })
}

export function useInsights(month: number, year: number) {
  return useQuery({
    queryKey: dashboardKeys.insights(month, year),
    queryFn: () => dashboardApi.getInsights(month, year),
  })
}

// É AQUI QUE ESTAVA O ERRO: Faltava a importação do useMutation e a declaração da função
export function useSimulateIncome() {
  return useMutation({
    mutationFn: (income: number) => dashboardApi.simulateIncome(income),
  })
}

export function useExpenseIncreases(month: number, year: number) {
  return useQuery({
    queryKey: dashboardKeys.expenseIncreases(month, year),
    queryFn: () => dashboardApi.getExpenseIncreases(month, year),
  })
}