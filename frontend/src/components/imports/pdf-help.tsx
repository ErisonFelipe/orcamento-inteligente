import { useState } from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { usePdfLayout } from "@/hooks/use-imports"

/** Gera o desenho do PDF sem os dados, para ajustar a leitura desse banco. */
export function PdfHelp({ files }: { files: File[] }) {
  const [layout, setLayout] = useState("")
  const layoutMutation = usePdfLayout()

  async function handleGenerate(file: File) {
    try {
      setLayout(await layoutMutation.mutateAsync(file))
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao gerar o modelo")
    }
  }

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(layout)
      toast.success("Modelo copiado")
    } catch {
      toast.error("Não foi possível copiar. Selecione o texto e copie.")
    }
  }

  return (
    <Card>
      <CardContent className="space-y-3">
        <div>
          <h2 className="font-semibold">O PDF não foi lido direito?</h2>
          <p className="text-sm text-muted-foreground">
            Gere um modelo e envie para quem mantém o app. Ele mostra só o desenho do extrato: números viram 9 e
            nomes viram &quot;aaa&quot;. Leia antes de enviar.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {files.map((file) => (
            <Button
              key={file.name} variant="outline" size="sm" className="max-w-full"
              disabled={layoutMutation.isPending} onClick={() => handleGenerate(file)}
            >
              <span className="truncate">Gerar modelo de {file.name}</span>
            </Button>
          ))}
        </div>
        {layout && (
          <>
            <textarea
              readOnly value={layout} aria-label="Modelo do PDF sem os dados"
              className="h-48 w-full rounded-md border border-input bg-background p-2 font-mono text-xs"
            />
            <Button size="sm" onClick={handleCopy}>Copiar modelo</Button>
          </>
        )}
      </CardContent>
    </Card>
  )
}
