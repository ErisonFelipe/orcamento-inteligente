import { toIsoDate } from "@/lib/format"

/** Linha do balanço que o app calcula a partir de outra aba. */
export type AutomaticLine = {
  explanation: string
  action: string
  path: () => string
  /** O saldo pode ser corrigido ali mesmo; as outras linhas são editadas na origem. */
  isCash?: boolean
}

/** Endereço da lista com tudo o que forma o saldo de hoje. */
export const countedTransactionsPath = () => `/transactions?date_to=${toIsoDate()}&page=1`

const cash: AutomaticLine = {
  explanation:
    "O saldo em conta é a soma das transações de todos os meses até hoje, mais o ajuste de saldo, se você fez um. Para tirá-lo daqui, exclua as transações que o formam.",
  action: "Ver essas transações",
  path: countedTransactionsPath,
  isCash: true,
}

/** Pelo nome que o backend dá a cada linha (services/balance.py). */
export const AUTOMATIC_LINES: Record<string, AutomaticLine> = {
  "Saldo em conta": cash,
  "Saldo negativo em conta": cash,
  "Investimentos": {
    explanation: "Este valor é a soma dos seus investimentos. Para tirá-lo daqui, exclua-os na aba Investimentos.",
    action: "Abrir Investimentos",
    path: () => "/investments",
  },
  "Parcelas a vencer": {
    explanation: "Este valor é a soma das compras parceladas que ainda vão vencer. Para tirá-lo daqui, exclua as parcelas.",
    action: "Ver as parcelas",
    path: () => `/transactions?type=expense&date_from=${toIsoDate()}&page=1`,
  },
}
