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

import { useSession } from "@/hooks/use-session"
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
      { label: "Organizar", to: "/organize", icon: ListChecks },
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

// 1. Componente com o conteúdo interno da sidebar (reutilizável)
export function SidebarContent({ onItemClick }: { onItemClick?: () => void }) {
  const { data: session } = useSession()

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
                  <Icon className="h-4 w-4" />
                  {item.label}
                </NavLink>
              )
            })}
          </div>
        ))}
      </nav>

      {/* Rodapé */}
      <div className="border-t border-border p-4">
        <NavLink to="/settings" onClick={onItemClick} className="block rounded-lg px-3 py-2 hover:bg-accent">
          <span className="block truncate text-sm font-medium">{session?.user?.name}</span>
          <span className="block truncate text-xs text-muted-foreground">{session?.user?.email}</span>
        </NavLink>
      </div>
    </div>
  )
}

// 2. Sidebar para Desktop
export function AppSidebar() {
  return (
    <aside className="hidden md:flex w-64 shrink-0 flex-col border-r border-border bg-card">
      <SidebarContent />
    </aside>
  )
}