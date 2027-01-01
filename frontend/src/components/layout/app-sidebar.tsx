import {
  ArrowLeftRight,
  LayoutDashboard,
  ListChecks,
  FileUp,
  FlaskConical,
  Settings,
  Target,
  Tags,
  Wallet,
  TrendingUp,
  Landmark,
} from "lucide-react"
import { NavLink } from "react-router-dom"
import { CalendarDays } from "lucide-react"

import { MONTHS_NEEDED } from "@/components/home/forecast-steps"
import { ProfileMenu } from "@/components/layout/profile-menu"
import { useFinancialProjection } from "@/hooks/use-dashboard"
import { useOrganizeOverview } from "@/hooks/use-organize"
import { countUncategorized } from "@/lib/organize"
import { cn } from "@/lib/utils"

type NavItem = {
  label: string
  to: string
  icon: React.ComponentType<{ className?: string }>
}

const navGroups: { title: string | null; items: NavItem[] }[] = [
  {
    title: null,
    items: [
      { label: "Início", to: "/dashboard", icon: LayoutDashboard },
      { label: "Transações", to: "/transactions", icon: ArrowLeftRight },
      { label: "Patrimônio", to: "/wealth", icon: Landmark },
    ],
  },
  {
    title: "Seus dados",
    items: [
      { label: "Importar extrato", to: "/import", icon: FileUp },
      { label: "Revisar lançamentos", to: "/organize", icon: ListChecks },
      { label: "Investimentos", to: "/investments", icon: TrendingUp },
    ],
  },
  {
    title: "Planejar",
    items: [
      { label: "Orçamento", to: "/budgets", icon: Target },
      { label: "Simulador", to: "/simulator", icon: FlaskConical },
      { label: "Calendário", to: "/calendar", icon: CalendarDays },
    ],
  },
  {
    title: "Ajustes",
    items: [
      { label: "Categorias", to: "/categories", icon: Tags },
      { label: "Configurações", to: "/settings", icon: Settings },
    ],
  },
]

/** O que espera uma ação da pessoa, por item do menu. */
function usePending(): Record<string, { count: number; text: string }> {
  const { data: organize } = useOrganizeOverview()
  const { data: projection } = useFinancialProjection()
  const uncategorized = organize ? countUncategorized(organize) : 0
  const months = projection ? Math.max(0, MONTHS_NEEDED - projection.history_months) : 0
  return {
    "/organize": {
      count: uncategorized,
      text: uncategorized === 1 ? "1 transação sem categoria" : `${uncategorized} transações sem categoria`,
    },
    "/import": {
      count: months,
      text: months === 1 ? "Falta 1 mês de extrato para a previsão" : `Faltam ${months} meses de extrato para a previsão`,
    },
  }
}

// 1. Componente com o conteúdo interno da sidebar (reutilizável)
export function SidebarContent({ onItemClick }: { onItemClick?: () => void }) {
  const pending = usePending()

  return (
    <div className="flex h-full flex-col">
      {/* Logo + nome do app */}
      <div className="flex h-16 items-center gap-2.5 border-b border-border px-6">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <Wallet className="h-5 w-5" />
        </div>
        <div className="flex flex-col leading-tight">
          <span className="text-sm font-semibold">Orçamento</span>
          <span className="text-xs text-muted-foreground">Inteligente</span>
        </div>
      </div>

      {/* Navegação */}
      <nav className="flex-1 space-y-5 overflow-y-auto p-4">
        {navGroups.map((group) => (
          <div key={group.title ?? "main"} className="space-y-1">
            {group.title && <p className="px-3 pb-1 text-xs font-medium text-muted-foreground">{group.title}</p>}
            {group.items.map((item) => {
              const Icon = item.icon
              const alert = pending[item.to]
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={onItemClick}
                  className={({ isActive }) =>
                    cn(
                      "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-primary/10 text-primary"
                        : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                    )
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="flex-1">{item.label}</span>
                  {alert?.count > 0 && (
                    <span
                      title={alert.text}
                      className="min-w-5 rounded-full bg-amber-400 px-1.5 text-center text-xs font-semibold leading-5 text-amber-950"
                    >
                      <span aria-hidden>{alert.count > 99 ? "99+" : alert.count}</span>
                      <span className="sr-only">{alert.text}</span>
                    </span>
                  )}
                </NavLink>
              )
            })}
          </div>
        ))}
      </nav>

      {/* Rodapé */}
      <div className="border-t border-border p-3">
        <ProfileMenu onNavigate={onItemClick} />
      </div>
    </div>
  )
}

// 2. Sidebar para Desktop. Fica presa à janela: sem isso, o rodapé iria para o fim da página.
export function AppSidebar() {
  return (
    <aside className="sticky top-0 hidden h-svh w-64 shrink-0 flex-col border-r border-border bg-card md:flex">
      <SidebarContent />
    </aside>
  )
}