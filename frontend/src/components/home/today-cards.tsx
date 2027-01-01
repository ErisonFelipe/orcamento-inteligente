import { useState, type ReactNode } from "react"
import { Scale, Trophy, Wallet, type LucideIcon } from "lucide-react"
import { Link } from "react-router-dom"

import { CashDialog } from "@/components/home/cash-dialog"
import { Card, CardContent } from "@/components/ui/card"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { formatCurrency } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { BalanceSheet, WealthLevel } from "@/types/balance"

const linkClass = "text-sm font-medium text-primary hover:underline"

const VERDICTS: Record<Exclude<WealthLevel, "negative">, string> = {
  unknown: "Ainda não dá para dizer",
  starting: "Ainda não",
  building: "Ainda não, mas está construindo",
  comfortable: "Quase lá",
  rich: "Sim",
}

/** As três respostas do topo: quanto há hoje, quanto isso vale e se já dá para se achar rico. */
export function TodayCards({ balance }: { balance: BalanceSheet }) {
  return (
    <div className="grid grid-cols-[repeat(auto-fit,minmax(min(17rem,100%),1fr))] gap-4">
      <CashCard balance={balance} />
      <NetWorthCard balance={balance} />
      <RichCard balance={balance} />
    </div>
  )
}

type KpiProps = { icon: LucideIcon; tone: string; title: string; children: ReactNode }

function Kpi({ icon: Icon, tone, title, children }: KpiProps) {
  return (
    <Card size="sm">
      <CardContent className="items-start gap-2">
        <div className="flex items-center gap-2">
          <span className={cn("flex size-8 items-center justify-center rounded-full", tone)}>
            <Icon className="size-4" aria-hidden />
          </span>
          <h2 className="text-sm font-medium text-muted-foreground">{title}</h2>
        </div>
        {children}
      </CardContent>
    </Card>
  )
}

function CashCard({ balance }: { balance: BalanceSheet }) {
  const [isEditing, setIsEditing] = useState(false)
  const cash = Number(balance.cash)
  const incomeLeft = Number(balance.month_income_left)

  return (
    <Kpi icon={Wallet} tone="bg-insight/10 text-insight" title="Nas contas hoje">
      <p className={cn("text-3xl font-bold tracking-tight", cash < 0 && "text-expense")}>{formatCurrency(cash)}</p>
      {incomeLeft > 0 && (
        <p className="text-sm text-muted-foreground">
          Ainda devem entrar {formatCurrency(incomeLeft)} até o fim do mês.
        </p>
      )}
      {balance.cash_is_set ? (
        <button type="button" className={linkClass} onClick={() => setIsEditing(true)}>
          Não bate com o banco? Corrigir
        </button>
      ) : (
        <button
          type="button" onClick={() => setIsEditing(true)}
          className="h-9 rounded-md bg-amber-400 px-4 text-sm font-semibold text-amber-950 hover:bg-amber-500"
        >
          Definir saldo atual
        </button>
      )}
      {isEditing && <CashDialog isFirst={!balance.cash_is_set} onClose={() => setIsEditing(false)} />}
    </Kpi>
  )
}

function NetWorthCard({ balance }: { balance: BalanceSheet }) {
  const netWorth = Number(balance.net_worth)
  const cash = Number(balance.cash)
  const invested = Number(balance.assets.find((line) => line.id === null && line.name === "Investimentos")?.value ?? 0)
  // O saldo aparece com sinal na própria linha, então sai dos dois totais.
  const goods = Number(balance.total_assets) - invested - Math.max(cash, 0)
  const debts = Number(balance.total_liabilities) - Math.max(-cash, 0)

  return (
    <Kpi icon={Scale} tone="bg-primary/10 text-primary" title="Patrimônio">
      <Popover>
        <PopoverTrigger openOnHover delay={150} className="group block rounded-sm text-left">
          <span className={cn("block text-3xl font-bold tracking-tight", netWorth < 0 && "text-expense")}>
            {formatCurrency(netWorth)}
          </span>
          <span className="mt-2 block text-sm font-medium text-primary group-hover:underline">Ver a conta</span>
        </PopoverTrigger>
        <PopoverContent>
          <p className="mb-2 font-semibold">Tudo que você tem, menos o que deve</p>
          <dl>
            <Part label="Em conta" value={cash} />
            <Part label="Investimentos" value={invested} />
            <Part label="Bens" value={goods} />
            <Part label="Dívidas" value={-debts} />
            <div className="mt-1 flex justify-between gap-4 border-t border-border pt-2 font-semibold">
              <dt>Patrimônio</dt>
              <dd>{formatCurrency(netWorth)}</dd>
            </div>
          </dl>
        </PopoverContent>
      </Popover>
    </Kpi>
  )
}

function Part({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex justify-between gap-4 py-1">
      <dt className="text-muted-foreground">{label}</dt>
      {/* `|| 0` evita mostrar "-R$ 0,00". */}
      <dd className={cn("font-medium", value < 0 && "text-expense")}>{formatCurrency(value || 0)}</dd>
    </div>
  )
}

function RichCard({ balance }: { balance: BalanceSheet }) {
  const { level } = balance.verdict

  return (
    <Kpi icon={Trophy} tone="bg-amber-400/15 text-amber-600 dark:text-amber-400" title="Estou rico?">
      {level === "negative" ? <TurnAround balance={balance} /> : (
        <p className="text-xl font-bold leading-9">{VERDICTS[level]}</p>
      )}
      <Link to="/wealth" className={cn(linkClass, "block")}>Ver por quê</Link>
    </Kpi>
  )
}

/** Quanto falta para o que a pessoa tem cobrir o que ela deve. */
function TurnAround({ balance }: { balance: BalanceSheet }) {
  // Para baixo: 100% só quando a diferença de fato acabar.
  const covered = Math.floor((Number(balance.total_assets) / Number(balance.total_liabilities)) * 100)

  return (
    <>
      <p>
        <strong className="text-base">Ainda não.</strong> Hoje suas dívidas superam seus bens
        em {formatCurrency(Math.abs(Number(balance.net_worth)))}.
      </p>
      <div
        className="h-2 w-full overflow-hidden rounded-full bg-secondary" role="progressbar"
        aria-label="Quanto das dívidas seus bens cobrem" aria-valuenow={covered} aria-valuemin={0} aria-valuemax={100}
      >
        <div className="h-full rounded-full bg-primary" style={{ width: `${covered}%` }} />
      </div>
      <p className="text-sm text-muted-foreground">
        O que você tem cobre {covered}% das dívidas. {paceText(balance.breakeven)}
      </p>
    </>
  )
}

function paceText(breakeven: BalanceSheet["breakeven"]): string {
  if (!breakeven?.has_history) return "Com 2 meses completos de histórico, o app estima quando você vira o jogo."
  const { months } = breakeven
  if (months === null) return "No ritmo atual, a conta não vira em 30 anos: é preciso sobrar mais por mês."
  if (months === 0) return "No ritmo atual, você vira o jogo ainda este mês."
  if (months === 1) return "No ritmo atual, falta cerca de 1 mês para virar o jogo."
  if (months < 24) return `No ritmo atual, faltam cerca de ${months} meses para virar o jogo.`
  const rest = months % 12
  const extra = rest === 0 ? "" : rest === 1 ? " e 1 mês" : ` e ${rest} meses`
  return `No ritmo atual, faltam cerca de ${Math.floor(months / 12)} anos${extra} para virar o jogo.`
}
