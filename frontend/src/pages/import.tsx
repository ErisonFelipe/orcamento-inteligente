import { useState, type ChangeEvent } from "react"
import { FileUp, Loader2 } from "lucide-react"
import { useNavigate } from "react-router-dom"
import { toast } from "sonner"

import { OpeningFields, SavedOpenings } from "@/components/imports/opening-balances"
import { PdfHelp } from "@/components/imports/pdf-help"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useCategories } from "@/hooks/use-categories"
import { useConfirmImport, usePreviewStatements } from "@/hooks/use-imports"
import { formatDate, formatTransactionAmount } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { StatementAccount, StatementItem, StatementPreview } from "@/types/statement"

function noteText(item: StatementItem, isCreditCard: boolean): string | null {
  switch (item.note) {
    case "already_imported":
      return "Já importado"
    case "possible_duplicate":
      return "Parece repetido: há uma transação de mesmo valor em data próxima"
    case "own_transfer":
      return "Transferência entre suas contas: não é receita nem despesa"
    case "unclear_sign":
      return "O PDF não deixa claro se o dinheiro entrou ou saiu: lance à mão"
    case "investment":
      return "Aplicação ou resgate: registre em Investimentos"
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
  // PDFs do último envio, para gerar o modelo se a leitura falhar.
  const [pdfs, setPdfs] = useState<File[]>([])
  const { data: categories = [] } = useCategories()
  const previewMutation = usePreviewStatements()
  const confirmMutation = useConfirmImport()
  const navigate = useNavigate()

  const items = preview?.items ?? []
  const selected = items.filter((item) => item.selected)
  const accounts = new Map(preview?.accounts.map((account) => [account.id, account]))
  const unverified = preview?.accounts.filter((account) => account.matches_balance !== true) ?? []
  const pdfNeedsHelp = pdfs.length > 0 && !previewMutation.isPending && (!preview || unverified.length > 0)
  const withOpening = preview?.accounts.filter((account) => account.opening) ?? []
  const openings = withOpening.flatMap(({ id, label, opening }) =>
    opening?.selected && opening.amount !== null
      ? [{ account_id: id, label, amount: opening.amount, date: opening.date }]
      : [],
  )

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? [])
    // Limpa o campo para que os mesmos arquivos possam ser escolhidos de novo.
    event.target.value = ""
    if (files.length === 0) return
    setPdfs(files.filter((file) => file.name.toLowerCase().endsWith(".pdf")))
    try {
      const result = await previewMutation.mutateAsync(files)
      const isEmpty = result.items.length === 0 && !result.accounts.some((account) => account.opening)
      if (isEmpty) toast.info("Os extratos não têm lançamentos.")
      setPreview(isEmpty ? null : result)
    } catch (err) {
      setPreview(null)
      toast.error(err instanceof Error ? err.message : "Erro ao ler o extrato", { duration: 10000 })
    }
  }

  function updateItem(id: string, changes: Partial<StatementItem>) {
    if (!preview) return
    setPreview({
      ...preview,
      items: preview.items.map((item) => (item.external_id === id ? { ...item, ...changes } : item)),
    })
  }

  /** A categoria vale para todos os lançamentos iguais, para não repetir a escolha. */
  function updateCategory(changed: StatementItem, categoryId: number | null) {
    if (!preview) return
    setPreview({
      ...preview,
      items: preview.items.map((item) =>
        item.description === changed.description && item.type === changed.type
          ? { ...item, category_id: categoryId }
          : item,
      ),
    })
  }

  function updateOpening(accountId: string, changes: Partial<NonNullable<StatementAccount["opening"]>>) {
    if (!preview) return
    setPreview({
      ...preview,
      accounts: preview.accounts.map((account) =>
        account.id === accountId && account.opening
          ? { ...account, opening: { ...account.opening, ...changes } }
          : account,
      ),
    })
  }

  async function handleConfirm() {
    try {
      const result = await confirmMutation.mutateAsync({
        items: selected.map(({ external_id, account_id, description, amount, type, date, category_id }) => ({
          external_id, account_id, description, amount, type, date, category_id,
          account: accounts.get(account_id)?.label.slice(0, 100) ?? null,
        })),
        openings,
      })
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
              <h2 className="font-semibold">Extratos de contas e cartões</h2>
              <p className="text-sm text-muted-foreground">
                Prefira OFX, que é mais confiável. Se o banco só oferecer PDF, serve o extrato da conta. Baixe no site ou no aplicativo do banco e escolha todos juntos, para o app reconhecer as
                transferências entre as suas contas. Você revisa tudo antes de gravar.
              </p>
            </div>
            <label
              className={cn(
                "inline-flex h-9 cursor-pointer items-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/90 focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2",
                previewMutation.isPending && "pointer-events-none opacity-60",
              )}
            >
              {previewMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
              {preview ? "Trocar arquivos" : "Escolher arquivos"}
              <input
                type="file" accept=".ofx,.pdf" multiple className="sr-only"
                onChange={handleFile} disabled={previewMutation.isPending}
              />
            </label>
          </div>
        </CardContent>
      </Card>

      {unverified.length > 0 && (
        <Card className="border-amber-500/50">
          <CardContent>
            <h2 className="font-semibold">Confira antes de importar</h2>
            <ul className="mt-1 space-y-1 text-sm">
              {unverified.map((account) => (
                <li key={account.id}>
                  <strong>{account.label}:</strong>{" "}
                  {account.matches_balance === false
                    ? "a soma dos lançamentos não chega ao saldo do banco. Algum foi lido errado ou ficou de fora."
                    : "o PDF não traz saldo suficiente para o app conferir a soma."}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {pdfNeedsHelp && <PdfHelp key={pdfs.map((file) => file.name).join()} files={pdfs} />}

      {withOpening.length > 0 && <OpeningFields accounts={withOpening} onChange={updateOpening} />}

      {preview && (
        <Card>
          <CardContent>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-4">
              <p className="text-sm text-muted-foreground">
                {selected.length} de {items.length} lançamentos selecionados
              </p>
              <Button onClick={handleConfirm} disabled={(selected.length === 0 && openings.length === 0) || confirmMutation.isPending}>
                {confirmMutation.isPending ? "Importando..." : `Importar ${selected.length}`}
              </Button>
            </div>

            <ul className="divide-y divide-border">
              {items.map((item) => {
                const note = noteText(item, accounts.get(item.account_id)?.is_credit_card ?? false)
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
                        <span className="block text-xs text-muted-foreground">
                          {formatDate(item.date)}
                          {accounts.size > 1 && ` · ${accounts.get(item.account_id)?.label}`}
                        </span>
                        {note && <span className="block text-xs text-amber-700 dark:text-amber-400">{note}</span>}
                      </span>
                    </label>
                    <select
                      aria-label={`Categoria de ${item.description}`}
                      className="h-8 w-40 rounded-md border border-input bg-background px-2 text-sm disabled:opacity-50"
                      value={item.category_id ?? ""} disabled={!item.selected}
                      onChange={(e) => updateCategory(item, e.target.value ? Number(e.target.value) : null)}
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

      {!preview && <SavedOpenings />}
    </div>
  )
}
