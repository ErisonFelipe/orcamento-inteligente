import { useEffect, useState } from "react"
import { Link, useLocation } from "react-router-dom"
import { FileUp, Plus, Menu } from "lucide-react"

import { Button, buttonVariants } from "@/components/ui/button"
import { ModeToggle } from "@/components/mode-toggle"
import { useTransactionDialog } from "@/contexts/transaction-dialog-context"
import {
  Sheet,
  SheetContent,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet"
import { cn } from "@/lib/utils"
import { SidebarContent } from "./app-sidebar"

type PageInfo = {
  title: string
  subtitle: string
}

const PAGES: Record<string, PageInfo> = {
  "/transactions": {
    title: "Transações",
    subtitle: "Gerencie suas receitas e despesas",
  },
  "/organize": {
    title: "Revisar lançamentos",
    subtitle: "Diga ao app o que é cada gasto",
  },
  "/import": {
    title: "Importar extrato",
    subtitle: "Traga os lançamentos do seu banco",
  },
  "/calendar": { 
    title: "Calendário", 
    subtitle: "Visão diária das suas finanças" 
  },
  "/investments": { 
    title: "Investimentos", 
    subtitle: "Seus aportes e patrimônio" 
  },
  "/wealth": {
    title: "Patrimônio",
    subtitle: "Seu balanço: o que você tem, menos o que deve",
  },
  "/dashboard": {
    title: "Início",
    subtitle: "Quanto você tem e para onde o dinheiro foi",
  },
  "/budgets": {
    title: "Orçamento",
    subtitle: "Limites mensais por categoria",
  },
  "/simulator": {
    title: "Simulador",
    subtitle: "Teste decisões antes de gastar",
  },
  "/categories": {
    title: "Categorias",
    subtitle: "Organize seus gastos por categoria",
  },
  "/settings": {
    title: "Configurações",
    subtitle: "Preferências do aplicativo",
  },
}

const FALLBACK: PageInfo = {
  title: "Orçamento Inteligente",
  subtitle: "",
}

export function AppHeader() {
  const { pathname } = useLocation()
  const { openCreate } = useTransactionDialog()
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false)
  
  const info = PAGES[pathname] ?? FALLBACK

  useEffect(() => {
    setIsMobileMenuOpen(false)
  }, [pathname])

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return
      if (event.key.toLowerCase() !== "n" && event.key !== "+") return
      // Quem está digitando, ou com uma janela ou lista aberta, não quer o atalho.
      const target = event.target as HTMLElement
      if (target.isContentEditable || target.closest("input, textarea, select")) return
      if (document.querySelector("[role=dialog], [role=alertdialog], [role=menu], [role=listbox]")) return
      event.preventDefault()
      openCreate()
    }
    window.addEventListener("keydown", handleKeyDown)
    return () => window.removeEventListener("keydown", handleKeyDown)
  }, [openCreate])

  return (
    <header className="flex h-16 items-center justify-between gap-2 border-b border-border bg-background/80 px-4 md:px-6 backdrop-blur">
      <div className="flex items-center gap-3 min-w-0">
        <Sheet open={isMobileMenuOpen} onOpenChange={setIsMobileMenuOpen}>
          {/* Usando o próprio trigger com as classes do Botão para evitar botão dentro de botão */}
          <SheetTrigger className="md:hidden inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground h-9 w-9 shrink-0 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring">
            <Menu className="h-5 w-5" />
            <span className="sr-only">Abrir menu</span>
          </SheetTrigger>
          <SheetContent side="left" className="p-0 w-64">
            <SheetTitle className="sr-only">Menu de Navegação</SheetTitle>
            <SidebarContent onItemClick={() => setIsMobileMenuOpen(false)} />
          </SheetContent>
        </Sheet>

        <div className="min-w-0">
          <h1 className="truncate text-lg font-semibold">{info.title}</h1>
          {info.subtitle ? (
            <p className="truncate text-xs text-muted-foreground">
              {info.subtitle}
            </p>
          ) : null}
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        {pathname === "/transactions" && (
          <Link to="/import" className={cn(buttonVariants({ variant: "outline", size: "sm" }), "hidden gap-2 lg:inline-flex")}>
            <FileUp className="h-4 w-4" />
            Importar extrato
          </Link>
        )}
        <Button
          size="sm" className="gap-2" onClick={openCreate}
          title="Nova transação (tecla N)" aria-keyshortcuts="N"
        >
          <Plus className="h-4 w-4" />
          <span className="hidden sm:inline">Nova transação</span>
          <span className="sr-only sm:hidden">Nova transação</span>
          <kbd className="hidden rounded border border-primary-foreground/40 px-1.5 font-sans text-xs leading-4 md:inline" aria-hidden>
            N
          </kbd>
        </Button>
        <ModeToggle />
      </div>
    </header>
  )
}