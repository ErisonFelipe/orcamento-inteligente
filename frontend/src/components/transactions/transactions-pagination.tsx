import { ChevronLeft, ChevronRight } from "lucide-react"

import { Button } from "@/components/ui/button"

type TransactionsPaginationProps = {
  page: number
  pageSize: number
  total: number
  onPageChange: (page: number) => void
}

/** A primeira, a última e as vizinhas da atual; `null` marca um salto. */
function pageNumbers(page: number, last: number): (number | null)[] {
  const visible = [...new Set([1, page - 1, page, page + 1, last])].filter((n) => n >= 1 && n <= last)
  return visible.flatMap((n, i) => (i > 0 && n - visible[i - 1] > 1 ? [null, n] : [n]))
}

export function TransactionsPagination({ page, pageSize, total, onPageChange }: TransactionsPaginationProps) {
  const last = Math.ceil(total / pageSize)
  if (last <= 1) return null
  const first = (page - 1) * pageSize + 1

  return (
    <nav aria-label="Páginas" className="flex flex-wrap items-center justify-between gap-3">
      <p className="text-sm text-muted-foreground">
        {first} a {Math.min(first + pageSize - 1, total)} de {total}
      </p>
      <div className="flex items-center gap-1">
        <Button variant="outline" size="icon-sm" aria-label="Página anterior" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
          <ChevronLeft />
        </Button>
        {pageNumbers(page, last).map((n, i) =>
          n === null ? <span key={`gap-${i}`} className="px-1 text-muted-foreground">…</span> : (
            <Button
              key={n} variant={n === page ? "default" : "ghost"} size="sm" className="min-w-8"
              aria-label={`Página ${n}`} aria-current={n === page ? "page" : undefined} onClick={() => onPageChange(n)}
            >
              {n}
            </Button>
          ),
        )}
        <Button variant="outline" size="icon-sm" aria-label="Próxima página" disabled={page >= last} onClick={() => onPageChange(page + 1)}>
          <ChevronRight />
        </Button>
      </div>
    </nav>
  )
}
