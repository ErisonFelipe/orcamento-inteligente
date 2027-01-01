import { useState } from "react"
import { Pencil, Plus, Trash2 } from "lucide-react"
import { useNavigate } from "react-router-dom"

import { AUTOMATIC_LINES } from "@/components/balance/automatic-lines"
import { BalanceDeleteDialog } from "@/components/balance/balance-delete-dialog"
import { BalanceItemDialog } from "@/components/balance/balance-item-dialog"
import { CashDialog } from "@/components/home/cash-dialog"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useBalance } from "@/hooks/use-balance"
import { formatCurrency, formatDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { BalanceKind, BalanceLine, BalanceSheet as BalanceSheetData, WealthLevel } from "@/types/balance"

const VERDICTS: Record<WealthLevel, { title: string; text: string }> = {
  unknown: {
    title: "Ainda não dá para dizer",
    text: "Falta um mês completo de despesas para comparar com o seu patrimônio.",
  },
  negative: { title: "Ainda não. Suas dívidas superam seus bens", text: "O primeiro passo é zerar essa diferença." },
  starting: { title: "Ainda não. Você está começando", text: "A próxima etapa é ter 6 meses de despesas guardados." },
  building: { title: "Ainda não, mas está construindo", text: "A próxima etapa é cobrir 5 anos de despesas." },
  comfortable: { title: "Quase. Você está confortável", text: "Falta chegar a 25 anos de despesas." },
  rich: { title: "Sim, você está rico", text: "Seu patrimônio cobre 25 anos ou mais das suas despesas atuais." },
}

function formatDuration(monthsText: string): string {
  const months = Math.floor(Number(monthsText))
  if (months < 1) return "menos de 1 mês"
  if (months < 24) return months === 1 ? "1 mês" : `${months} meses`
  return `${Math.floor(months / 12)} anos`
}

export function BalanceSheet() {
  const { data, isLoading, isError, refetch } = useBalance()
  const [editing, setEditing] = useState<{ kind: BalanceKind; line: BalanceLine | null } | null>(null)
  const [deleting, setDeleting] = useState<{ kind: BalanceKind; line: BalanceLine } | null>(null)
  const [isCashOpen, setIsCashOpen] = useState(false)
  const navigate = useNavigate()

  function handleEdit(kind: BalanceKind, line: BalanceLine) {
    const automatic = line.id === null ? AUTOMATIC_LINES[line.name] : undefined
    if (!automatic) setEditing({ kind, line })
    else if (automatic.isCash) setIsCashOpen(true)
    else navigate(automatic.path())
  }

  if (isLoading) return <Skeleton className="h-96 w-full rounded-xl" />
  if (isError || !data) {
    return (
      <div className="p-8 text-center text-destructive">
        <p>Erro ao carregar o balanço.</p>
        <Button variant="outline" className="mt-4" onClick={() => refetch()}>Tentar novamente</Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <VerdictCard data={data} />

      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Side
          title="Ativo" subtitle="O que você tem" lines={data.assets} total={data.total_assets}
          addLabel="Adicionar bem" onAdd={() => setEditing({ kind: "asset", line: null })}
          onEdit={(line) => handleEdit("asset", line)} onDelete={(line) => setDeleting({ kind: "asset", line })}
        />
        <Side
          title="Passivo" subtitle="O que você deve" lines={data.liabilities} total={data.total_liabilities}
          addLabel="Adicionar dívida" isDebt onAdd={() => setEditing({ kind: "liability", line: null })}
          onEdit={(line) => handleEdit("liability", line)} onDelete={(line) => setDeleting({ kind: "liability", line })}
        />
      </div>

      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Card>
          <CardContent>
            <h2 className="font-semibold">Resultado do mês</h2>
            <p className="mb-4 text-sm text-muted-foreground">Média dos últimos meses completos</p>
            <Row label="Receitas" value={data.monthly_income} />
            <Row label="Despesas" value={data.monthly_expense} negative />
            <Row
              label={Number(data.monthly_result) >= 0 ? "Você enriquece por mês" : "Você empobrece por mês"}
              value={String(Math.abs(Number(data.monthly_result)))} total
              tone={Number(data.monthly_result) >= 0 ? "text-income" : "text-expense"}
            />
          </CardContent>
        </Card>
        <FlowCard data={data} />
      </div>

      {editing && (
        <BalanceItemDialog kind={editing.kind} line={editing.line} onClose={() => setEditing(null)} />
      )}
      {deleting && (
        <BalanceDeleteDialog
          kind={deleting.kind} line={deleting.line} onClose={() => setDeleting(null)}
          automatic={deleting.line.id === null ? AUTOMATIC_LINES[deleting.line.name] : undefined}
        />
      )}
      {isCashOpen && <CashDialog onClose={() => setIsCashOpen(false)} />}
    </div>
  )
}

function VerdictCard({ data }: { data: BalanceSheetData }) {
  const { level, months_covered, target } = data.verdict
  const verdict = VERDICTS[level]
  const netWorth = Number(data.net_worth)
  const progress = target === null ? 0 : Math.max(0, Math.min(100, (netWorth / Number(target)) * 100))

  return (
    <Card className="border-primary/20 bg-primary/5">
      <CardContent className="space-y-5">
        <div>
          <p className="text-sm text-muted-foreground">Estou rico?</p>
          <h2 className="text-2xl font-bold">{verdict.title}</h2>
          <p className="text-sm text-muted-foreground">{verdict.text}</p>
        </div>

        <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
          <div>
            <p className="text-sm text-muted-foreground">Patrimônio líquido</p>
            <p className={cn("text-4xl font-bold tracking-tight", netWorth < 0 && "text-expense")}>
              {formatCurrency(netWorth)}
            </p>
          </div>
          {months_covered !== null && netWorth > 0 && (
            <p className="text-sm text-muted-foreground">
              Cobre <strong className="text-foreground">{formatDuration(months_covered)}</strong> das suas despesas
            </p>
          )}
        </div>

        {target !== null && (
          <div className="space-y-1.5">
            <div
              className="h-2 overflow-hidden rounded-full bg-muted" role="progressbar"
              aria-label="Caminho até ser rico" aria-valuenow={Math.round(progress)} aria-valuemin={0} aria-valuemax={100}
            >
              <div className="h-full rounded-full bg-primary" style={{ width: `${progress}%` }} />
            </div>
            <p className="text-sm text-muted-foreground">
              {progress.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}% do caminho até {formatCurrency(target)}
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

type SideProps = {
  title: string
  subtitle: string
  lines: BalanceLine[]
  total: string
  addLabel: string
  isDebt?: boolean
  onAdd: () => void
  onEdit: (line: BalanceLine) => void
  onDelete: (line: BalanceLine) => void
}

function Side({ title, subtitle, lines, total, addLabel, isDebt = false, onAdd, onEdit, onDelete }: SideProps) {
  return (
    <Card>
      <CardContent>
        <div className="mb-3 flex items-start justify-between gap-4">
          <div>
            <h2 className="font-semibold">{title}</h2>
            <p className="text-sm text-muted-foreground">{subtitle}</p>
          </div>
          <Button variant="outline" size="sm" onClick={onAdd}>
            <Plus className="h-4 w-4" /> {addLabel}
          </Button>
        </div>
        <ul className="divide-y divide-border">
          {lines.map((line) => (
            <li key={line.id ?? line.name} className="flex items-center justify-between gap-4 py-3">
              <div className="min-w-0">
                <p className="break-words text-sm font-medium">{line.name}</p>
                <Flow value={line.monthly_flow} />
                {isDebt && line.id !== null && <Installments line={line} />}
              </div>
              <div className="flex shrink-0 items-center gap-1">
                <span className="mr-1 text-sm font-semibold">{formatCurrency(line.value)}</span>
                <Button
                  variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground"
                  title="Editar" aria-label={`Editar ${line.name}`} onClick={() => onEdit(line)}
                >
                  <Pencil className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-destructive"
                  title="Excluir" aria-label={`Excluir ${line.name}`} onClick={() => onDelete(line)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </li>
          ))}
          {lines.length === 0 && <li className="py-3 text-sm text-muted-foreground">Nada por aqui.</li>}
        </ul>
        <Row label={`Total do ${title.toLowerCase()}`} value={total} total />
      </CardContent>
    </Card>
  )
}

function Installments({ line }: { line: BalanceLine }) {
  let text = "Falta a data da próxima parcela para entrar nas transações"
  if (Number(line.value) === 0) text = "Quitada"
  else if (line.next_due) {
    text = `Próxima em ${formatDate(line.next_due)}, ${line.installments_left === 1 ? "falta 1" : `faltam ${line.installments_left}`}`
  } else if (Number(line.monthly_flow) >= 0) return null
  return <p className="text-xs text-muted-foreground">{text}</p>
}

function Flow({ value }: { value: string }) {
  const flow = Number(value)
  if (flow === 0) return null
  return (
    <p className={cn("text-xs", flow > 0 ? "text-income" : "text-expense")}>
      {flow > 0 ? "Põe" : "Tira"} {formatCurrency(Math.abs(flow))} por mês
    </p>
  )
}

function FlowCard({ data }: { data: BalanceSheetData }) {
  const positive = Number(data.positive_flow)
  const expense = Number(data.monthly_expense)
  const difference = positive - Number(data.negative_flow)

  return (
    <Card>
      <CardContent>
        <h2 className="font-semibold">Contas positivas e negativas</h2>
        <p className="mb-4 text-sm text-muted-foreground">O que seus bens e dívidas põem e tiram por mês</p>
        <Row label="Positivas, põem dinheiro" value={data.positive_flow} />
        <Row label="Negativas, tiram dinheiro" value={data.negative_flow} negative />
        <Row
          label="Diferença" value={String(difference)} total
          tone={difference >= 0 ? "text-income" : "text-expense"}
        />
        {positive > 0 && expense > 0 && (
          <p className="mt-3 text-sm text-muted-foreground">
            Suas contas positivas pagam {Math.round((positive / expense) * 100)}% das suas despesas.
          </p>
        )}
      </CardContent>
    </Card>
  )
}

type RowProps = { label: string; value: string; negative?: boolean; total?: boolean; tone?: string }

function Row({ label, value, negative = false, total = false, tone }: RowProps) {
  return (
    <div className={cn("flex justify-between gap-4 py-2 text-sm", total && "border-t border-border pt-3 font-semibold")}>
      <span>{label}</span>
      <span className={tone}>{negative && Number(value) > 0 && "- "}{formatCurrency(value)}</span>
    </div>
  )
}
