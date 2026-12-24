import { useState, type ChangeEvent } from "react"
import { FileUp, Loader2 } from "lucide-react"
import { useNavigate } from "react-router-dom"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useCategories } from "@/hooks/use-categories"
import { useConfirmImport, usePreviewStatement } from "@/hooks/use-imports"
import { formatDate, formatTransactionAmount } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { StatementItem, StatementPreview } from "@/types/statement"

function noteText(item: StatementItem, isCreditCard: boolean): string | null {
  switch (item.note) {
    case "already_imported":
      return "Já importado"
    case "possible_duplicate":
      return "Parece repetido: há uma transação de mesmo valor em data próxima"
    case "card_payment":
      return isCreditCard
        ? "Pagamento da fatura: não é uma receita"
        : "Pagamento de fatura: desmarque se você também importa o cartão"
    default:
      return null
  }
}

export function ImportPage() {
  const [preview, setPreview] = useState<StatementPreview | null>(null)
  const { data: categories = [] } = useCategories()
  const previewMutation = usePreviewStatement()
  const confirmMutation = useConfirmImport()
  const navigate = useNavigate()

  const items = preview?.items ?? []
  const selected = items.filter((item) => item.selected)

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    // Limpa o campo para que o mesmo arquivo possa ser escolhido de novo.
    event.target.value = ""
    if (!file) return
    try {
      const result = await previewMutation.mutateAsync(file)
      if (result.items.length === 0) toast.info("O extrato não tem lançamentos.")
      setPreview(result.items.length > 0 ? result : null)
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao ler o extrato")
    }
  }

  function updateItem(id: string, changes: Partial<StatementItem>) {
    if (!preview) return
    setPreview({
      ...preview,
      items: preview.items.map((item) => (item.external_id === id ? { ...item, ...changes } : item)),
    })
  }

  async function handleConfirm() {
    try {
      const result = await confirmMutation.mutateAsync(
        selected.map(({ external_id, description, amount, type, date, category_id }) => ({
          external_id, description, amount, type, date, category_id,
        })),
      )
      toast.success(
        result.created === 1 ? "1 transação importada" : `${result.created} transações importadas`,
      )
      navigate("/transactions")
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao importar")
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardContent>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="max-w-xl">
              <h2 className="font-semibold">Extrato da conta ou do cartão, em OFX</h2>
              <p className="text-sm text-muted-foreground">
                Baixe o arquivo no site ou no aplicativo do banco. Você revisa tudo antes de gravar.
              </p>
            </div>
            <label
              className={cn(
                "inline-flex h-9 cursor-pointer items-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90 focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2",
                previewMutation.isPending && "pointer-events-none opacity-60",
              )}
            >
              {previewMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
              {preview ? "Trocar arquivo" : "Escolher arquivo"}
              <input
                type="file" accept=".ofx" className="sr-only"
                onChange={handleFile} disabled={previewMutation.isPending}
              />
            </label>
          </div>
        </CardContent>
      </Card>

      {preview && (
        <Card>
          <CardContent>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-4">
              <p className="text-sm text-muted-foreground">
                {selected.length} de {items.length} lançamentos selecionados
              </p>
              <Button onClick={handleConfirm} disabled={selected.length === 0 || confirmMutation.isPending}>
                {confirmMutation.isPending ? "Importando..." : `Importar ${selected.length}`}
              </Button>
            </div>

            <ul className="divide-y divide-border">
              {items.map((item) => {
                const note = noteText(item, preview.is_credit_card)
                const locked = item.note === "already_imported"
                return (
                  <li key={item.external_id} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
                    <label className={cn("flex min-w-0 flex-1 basis-64 items-start gap-3", !item.selected && "opacity-60")}>
                      <input
                        type="checkbox" className="mt-1 h-4 w-4 shrink-0 accent-primary"
                        checked={item.selected} disabled={locked}
                        onChange={(e) => updateItem(item.external_id, { selected: e.target.checked })}
                      />
                      <span className="min-w-0">
                        <span className="block break-words text-sm font-medium">{item.description}</span>
                        <span className="block text-xs text-muted-foreground">{formatDate(item.date)}</span>
                        {note && <span className="block text-xs text-amber-700 dark:text-amber-400">{note}</span>}
                      </span>
                    </label>
                    <select
                      aria-label={`Categoria de ${item.description}`}
                      className="h-8 w-40 rounded-md border border-input bg-background px-2 text-sm disabled:opacity-50"
                      value={item.category_id ?? ""} disabled={!item.selected}
                      onChange={(e) => updateItem(item.external_id, {
                        category_id: e.target.value ? Number(e.target.value) : null,
                      })}
                    >
                      <option value="">Sem categoria</option>
                      {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                    </select>
                    <span className={cn(
                      "ml-auto w-32 text-right text-sm font-semibold",
                      item.type === "income" ? "text-income" : "text-expense",
                      !item.selected && "opacity-60",
                    )}>
                      {formatTransactionAmount(item.amount, item.type)}
                    </span>
                  </li>
                )
              })}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
