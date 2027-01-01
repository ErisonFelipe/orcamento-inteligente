import { Plus, TrendingUp } from "lucide-react"
import { useState } from "react"

import { AporteDialog } from "@/components/investments/aporte-dialog"
import { DeleteDialog } from "@/components/investments/delete-dialog"
import { EditDialog } from "@/components/investments/edit-dialog"
import { HistoryDialog } from "@/components/investments/history-dialog"
import { InvestmentMenu, type InvestmentAction } from "@/components/investments/investment-menu"
import { InvestmentsList } from "@/components/investments/investments-list"
import { InvestmentsSummary } from "@/components/investments/investments-summary"
import { MoveDialog } from "@/components/investments/move-dialog"
import { ValueDialog } from "@/components/investments/value-dialog"
import { Button } from "@/components/ui/button"
import { useInvestments } from "@/hooks/use-investments"
import { currentValue, isCash, isClosed, TYPE_SUGGESTIONS } from "@/lib/investments"
import type { InvestmentRead } from "@/types/investment"

type OpenDialog = { action: "aporte"; usesOnlyCash: boolean } | { action: InvestmentAction; id: number }

export function InvestmentsPage() {
  const { data, isLoading, isError } = useInvestments()
  const [dialog, setDialog] = useState<OpenDialog | null>(null)
  const close = () => setDialog(null)

  const items = data?.items ?? []
  const cashItems = items.filter((inv) => isCash(inv) && !isClosed(inv))
  const assets = items.filter((inv) => !isCash(inv) && !isClosed(inv))
  const closed = items.filter((inv) => !isCash(inv) && isClosed(inv))
  const cash = cashItems.reduce((sum, inv) => sum + currentValue(inv), 0)

  const handleAction = (action: InvestmentAction, { id }: InvestmentRead) => setDialog({ action, id })

  if (isLoading) return <div className="p-8 text-center text-muted-foreground">Carregando investimentos...</div>
  if (isError) return <div className="p-8 text-center text-destructive">Erro ao carregar os investimentos. Verifique se o backend está rodando.</div>

  function renderDialog(action: InvestmentAction, investment: InvestmentRead) {
    switch (action) {
      case "value": return <ValueDialog investment={investment} onClose={close} />
      case "edit": return <EditDialog investment={investment} onClose={close} />
      case "history": return <HistoryDialog investment={investment} onClose={close} />
      case "delete": return <DeleteDialog investment={investment} onClose={close} />
      default: return <MoveDialog investment={investment} kind={action} cash={cash} onClose={close} />
    }
  }

  // Pelo id, para o diálogo acompanhar o que mudou enquanto está aberto.
  const selected = dialog && "id" in dialog ? items.find((inv) => inv.id === dialog.id) : undefined

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold">Meus Investimentos</h2>
          <p className="text-sm text-muted-foreground">O que você aplicou e o que está parado esperando virar investimento.</p>
        </div>
        <Button onClick={() => setDialog({ action: "aporte", usesOnlyCash: false })} className="gap-2">
          <Plus className="h-4 w-4" /> Novo Aporte
        </Button>
      </div>

      {items.length > 0 && (
        <InvestmentsSummary
          items={items} cashItems={cashItems} onInvest={() => setDialog({ action: "aporte", usesOnlyCash: true })}
          actionsFor={(inv) => <InvestmentMenu investment={inv} onAction={handleAction} />}
        />
      )}

      {items.length === 0 ? (
        <div className="text-center py-12 border border-dashed rounded-lg">
          <TrendingUp className="h-10 w-10 text-muted-foreground mx-auto mb-2 opacity-50" />
          <p className="text-muted-foreground">Nenhum investimento registrado.</p>
        </div>
      ) : (
        <InvestmentsList assets={assets} closed={closed} onAction={handleAction} />
      )}

      <datalist id="investment-types">
        {TYPE_SUGGESTIONS.map((type) => <option key={type} value={type} />)}
      </datalist>
      {dialog?.action === "aporte" && "usesOnlyCash" in dialog && (
        <AporteDialog cash={cash} usesOnlyCash={dialog.usesOnlyCash} onClose={close} />
      )}
      {dialog && dialog.action !== "aporte" && selected && renderDialog(dialog.action, selected)}
    </div>
  )
}
