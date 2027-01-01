/**
 * Lê um número ou uma conta simples ("1600 * 2"). Aceita a vírgula decimal:
 * "36,80" é 36.8 e "1.234,56" é 1234.56. Devolve null se não der para ler.
 */
export function parseMath(expression: string): number | null {
  const normalized = expression.replace(/[\d.,]+/g, (number) =>
    number.includes(",") ? number.replace(/\./g, "").replace(",", ".") : number,
  )
  const sanitized = normalized.replace(/[^0-9+\-*/().\s]/g, "")
  if (!sanitized.trim()) return null
  try {
    const result: unknown = new Function(`return ${sanitized}`)()
    return typeof result === "number" && Number.isFinite(result) ? result : null
  } catch {
    return null
  }
}

/** O resultado com duas casas, ou o próprio texto se não for uma conta. */
export function evaluateMath(expression: string): string {
  return parseMath(expression)?.toFixed(2) ?? expression
}
