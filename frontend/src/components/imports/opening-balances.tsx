import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { useDeleteOpening, useOpenings } from "@/hooks/use-imports"
import { formatCurrency, formatDate } from "@/lib/format"
import type { StatementAccount } from "@/types/statement"

type OpeningFieldsProps = {
  accounts: StatementAccount[]
  onChange: (accountId: string, changes: Partial<NonNullable<StatementAccount["opening"]>>) => void
}

/** Saldos iniciais sugeridos pelos extratos, para conferir antes de gravar. */
export function OpeningFields({ accounts, onChange }: OpeningFieldsProps) {
  return (
    <Card>
      <CardContent>
        <h2 className="font-semibold">Saldo inicial das contas</h2>
        <p className="mb-3 text-sm text-muted-foreground">
          Quanto havia antes do primeiro lançamento, pelo saldo que o banco informa. Entra no saldo, mas não
          conta como receita. Desmarque se você já lançou esse valor nas transações.
        </p>
        <ul className="divide-y divide-border">
          {accounts.map(({ id, label, opening }) => opening && (
            <li key={id} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <label className="flex min-w-0 flex-1 basis-56 items-start gap-3">
                <input
                  type="checkbox" className="mt-1 h-4 w-4 shrink-0 accent-primary"
                  checked={opening.selected}
                  onChange={(e) => onChange(id, { selected: e.target.checked })}
                />
                <span className="min-w-0">
                  <span className="block break-words text-sm font-medium">{label}</span>
                  <span className="block text-xs text-muted-foreground">Saldo em {formatDate(opening.date)}</span>
                  {opening.amount === null && (
                    <span className="block text-xs text-amber-700 dark:text-amber-400">
                      O extrato não informa o saldo. Digite, se souber.
                    </span>
                  )}
                </span>
              </label>
              <Input
                type="number" step="0.01" className="w-36 text-right" aria-label={`Saldo inicial de ${label} (R$)`}
                value={opening.amount ?? ""}
                onChange={(e) => onChange(id, {
                  amount: e.target.value || null, selected: e.target.value !== "",
                })}
              />
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}

/** Saldos iniciais já gravados, que podem ser desfeitos. */
export function SavedOpenings() {
  const { data: openings = [] } = useOpenings()
  const remove = useDeleteOpening()
  if (openings.length === 0) return null

  function handleDelete(accountId: string) {
    remove.mutate(accountId, {
      onSuccess: () => toast.success("Saldo inicial excluído"),
      onError: (err) => toast.error(err instanceof Error ? err.message : "Erro ao excluir"),
    })
  }

  return (
    <Card>
      <CardContent>
        <h2 className="font-semibold">Saldos iniciais gravados</h2>
        <p className="mb-3 text-sm text-muted-foreground">
          Se algum estiver errado, exclua e envie o extrato da conta de novo.
        </p>
        <ul className="divide-y divide-border">
          {openings.map((opening) => (
            <li key={opening.account_id} className="flex items-center justify-between gap-4 py-3">
              <div className="min-w-0">
                <p className="break-words text-sm font-medium">{opening.label}</p>
                <p className="text-xs text-muted-foreground">{formatDate(opening.date)}</p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <span className="text-sm font-semibold">{formatCurrency(opening.amount)}</span>
                <Button
                  variant="ghost" size="sm" disabled={remove.isPending}
                  aria-label={`Excluir saldo inicial de ${opening.label}`}
                  onClick={() => handleDelete(opening.account_id)}
                >
                  Excluir
                </Button>
              </div>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
