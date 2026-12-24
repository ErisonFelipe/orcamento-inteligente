import { useState, type FormEvent } from "react"
import { X } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { useCategories } from "@/hooks/use-categories"
import { useAddOwnName, useCategorizeGroup, useDeleteOwnName, useOrganizeOverview } from "@/hooks/use-organize"
import { formatTransactionAmount } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { OrganizeOverview, UncategorizedGroup } from "@/types/organize"

const PAGE_SIZE = 15

function showError(err: unknown) {
  toast.error(err instanceof Error ? err.message : "Erro ao salvar")
}

export function OrganizePage() {
  const { data, isLoading, isError, refetch } = useOrganizeOverview()

  if (isLoading) return <Skeleton className="h-96 w-full rounded-xl" />
  if (isError || !data) {
    return (
      <div className="p-8 text-center text-destructive">
        <p>Erro ao carregar as transações.</p>
        <Button variant="outline" className="mt-4" onClick={() => refetch()}>Tentar novamente</Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <OwnNames names={data.own_names} />
      <Groups groups={data.groups} />
    </div>
  )
}

function OwnNames({ names }: { names: OrganizeOverview["own_names"] }) {
  const [name, setName] = useState("")
  const add = useAddOwnName()
  const remove = useDeleteOwnName()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    add.mutate(name, { onSuccess: () => setName(""), onError: showError })
  }

  return (
    <Card>
      <CardContent>
        <h2 className="font-semibold">Qual é o seu nome nos extratos?</h2>
        <p className="text-sm text-muted-foreground">
          Pix entre as suas próprias contas não é gasto nem receita. O app tira da conta tudo que citar este nome.
        </p>
        <form onSubmit={handleSubmit} className="mt-3 flex max-w-lg gap-2">
          <Input
            aria-label="Seu nome nos extratos" placeholder="Nome completo, como o banco escreve"
            required minLength={5} maxLength={100} value={name} onChange={(e) => setName(e.target.value)}
          />
          <Button type="submit" disabled={add.isPending}>Salvar</Button>
        </form>
        {names.length > 0 && (
          <ul className="mt-3 flex flex-wrap gap-2">
            {names.map((item) => (
              <li key={item.name} className="flex items-center gap-2 rounded-full bg-muted py-1 pl-3 pr-1 text-sm">
                <span className="capitalize">{item.name}</span>
                <span className="text-muted-foreground">
                  {item.transactions === 1 ? "1 transação" : `${item.transactions} transações`}
                </span>
                <Button
                  variant="ghost" size="icon" className="h-6 w-6 rounded-full" disabled={remove.isPending}
                  aria-label={`Excluir ${item.name}`}
                  onClick={() => remove.mutate(item.name, { onError: showError })}
                >
                  <X className="h-3.5 w-3.5" />
                </Button>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

function Groups({ groups }: { groups: UncategorizedGroup[] }) {
  const { data: categories = [] } = useCategories()
  const categorize = useCategorizeGroup()
  const [visible, setVisible] = useState(PAGE_SIZE)

  if (groups.length === 0) {
    return (
      <Card>
        <CardContent>
          <h2 className="font-semibold">Tudo tem categoria</h2>
          <p className="text-sm text-muted-foreground">Não há nada para organizar.</p>
        </CardContent>
      </Card>
    )
  }

  function handleChange(group: UncategorizedGroup, categoryId: number) {
    categorize.mutate({ ids: group.transaction_ids, categoryId }, {
      onSuccess: () => toast.success(`${group.title} organizado`),
      onError: showError,
    })
  }

  return (
    <Card>
      <CardContent>
        <h2 className="font-semibold">Sem categoria</h2>
        <p className="text-sm text-muted-foreground">
          Os maiores valores vêm primeiro. A escolha vale para todas as transações do grupo e para os próximos extratos.
        </p>
        <ul className="mt-2 divide-y divide-border">
          {groups.slice(0, visible).map((group) => (
            <li key={`${group.type}-${group.title}`} className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
              <div className="min-w-0 flex-1 basis-56">
                <p className="break-words text-sm font-medium">{group.title}</p>
                <p className="text-xs text-muted-foreground">
                  {[group.detail, group.count === 1 ? "1 vez" : `${group.count} vezes`].filter(Boolean).join(" · ")}
                </p>
              </div>
              <select
                aria-label={`Categoria de ${group.title}`} value="" disabled={categorize.isPending}
                className="h-9 w-44 rounded-md border border-input bg-background px-2 text-sm"
                onChange={(e) => handleChange(group, Number(e.target.value))}
              >
                <option value="" disabled>Escolher categoria</option>
                {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
              </select>
              <span className={cn(
                "ml-auto w-32 text-right text-sm font-semibold",
                group.type === "income" ? "text-income" : "text-expense",
              )}>
                {formatTransactionAmount(group.total, group.type)}
              </span>
            </li>
          ))}
        </ul>
        {groups.length > visible && (
          <Button variant="outline" className="mt-3" onClick={() => setVisible(visible + PAGE_SIZE)}>
            Mostrar mais ({groups.length - visible})
          </Button>
        )}
      </CardContent>
    </Card>
  )
}
