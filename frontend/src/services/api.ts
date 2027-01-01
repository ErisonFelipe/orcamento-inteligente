import axios, { AxiosError } from "axios"

import type {
  TransactionCreate,
  BulkResult,
  ExportFormat,
  TransactionFilters,
  TransactionListQuery,
  TransactionListResult,
  TransactionRead,
  TransactionUpdate,
  TransactionPredictResult,
  TransactionBulkCreate,
} from "@/types/transaction"
import type {
  CategoryCreate,
  CategoryRead,
  CategoryUpdate,
} from "@/types/category"
import type { 
  DashboardSummary, 
  AnnualWealthSummary, 
  ProjectionResponse, 
} from "@/types/dashboard"
import type { BudgetOverview } from "@/types/budget"
import type { CutSuggestion, SimulationRequest, SimulationResponse } from "@/types/simulation"
import type { ImportItem, ImportResult, Opening, StatementPreview } from "@/types/statement"
import type { LoginPayload, RegisterPayload, Session } from "@/types/session"
import type { OrganizeOverview } from "@/types/organize"
import type { BalanceItemWrite, BalanceSheet } from "@/types/balance"
import type { AporteCreate, EventCreate, InvestmentEvent, InvestmentListResult, InvestmentRead, InvestmentUpdate } from "@/types/investment"

const API_BASE_URL = "/api/v1"

/** Emitido quando a API recusa uma requisição por falta de sessão. */
export const SESSION_EXPIRED_EVENT = "session-expired"

export class ApiError extends Error {
  readonly status: number
  readonly detail: unknown

  constructor(message: string, status: number, detail: unknown = null) {
    super(message)
    this.name = "ApiError"
    this.status = status
    this.detail = detail
  }
}

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10_000,
  headers: { "Content-Type": "application/json" },
  // Lista vira parâmetro repetido (category=A&category=B), como a API espera.
  paramsSerializer: { indexes: null },
})

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (!error.response) {
      return Promise.reject(
        new ApiError("Sem conexão com o servidor. Verifique se o backend está rodando.", 0),
      )
    }

    const { status, data } = error.response
    const detail = (data as { detail?: unknown } | undefined)?.detail

    let message: string
    if (typeof detail === "string") {
      message = detail
    } else if (Array.isArray(detail)) {
      message = detail
        .map((e: { loc?: unknown; msg?: string }) => {
          const campo = Array.isArray(e.loc) ? e.loc.slice(1).join(".") : ""
          return campo ? `${campo}: ${e.msg ?? ""}` : e.msg ?? ""
        })
        .join("; ")
    } else {
      message = defaultMessageFor(status)
    }

    if (status === 401 && !error.config?.url?.startsWith("/auth/")) {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
    }

    return Promise.reject(new ApiError(message, status, detail))
  },
)

function defaultMessageFor(status: number): string {
  switch (status) {
    case 400: return "Requisição inválida."
    case 401: return "Não autenticado."
    case 403: return "Sem permissão."
    case 404: return "Recurso não encontrado."
    case 422: return "Dados inválidos."
    case 500: return "Erro interno do servidor."
    default: return `Erro inesperado (${status}).`
  }
}

export const authApi = {
  async getSession(): Promise<Session> {
    const response = await api.get<Session>("/auth/session")
    return response.data
  },

  async login(payload: LoginPayload): Promise<void> {
    await api.post("/auth/login", payload)
  },

  async register(payload: RegisterPayload): Promise<void> {
    await api.post("/auth/register", payload)
  },

  async logout(): Promise<void> {
    await api.post("/auth/logout")
  },
}

// ============================================================
// API de Transações
// ============================================================

export const transactionsApi = {
  async list(filters: TransactionListQuery = {}): Promise<TransactionListResult> {
    const response = await api.get<TransactionListResult>("/transactions", {
      params: filters,
    })
    return response.data
  },

  async get(id: number): Promise<TransactionRead> {
    const response = await api.get<TransactionRead>(`/transactions/${id}`)
    return response.data
  },

  async create(payload: TransactionCreate): Promise<TransactionRead> {
    const response = await api.post<TransactionRead>("/transactions", payload)
    return response.data
  },

  async update(id: number, payload: TransactionUpdate): Promise<TransactionRead> {
    const response = await api.patch<TransactionRead>(`/transactions/${id}`, payload)
    return response.data
  },

  async getSeries(id: number): Promise<TransactionRead[]> {
    const response = await api.get<TransactionRead[]>(`/transactions/${id}/series`)
    return response.data
  },

  async getIds(filters: TransactionFilters): Promise<number[]> {
    const response = await api.get<number[]>("/transactions/ids", { params: filters })
    return response.data
  },

  async getAccounts(): Promise<string[]> {
    const response = await api.get<string[]>("/transactions/accounts")
    return response.data
  },

  async deleteMany(ids: number[]): Promise<BulkResult> {
    const response = await api.post<BulkResult>("/transactions/actions/delete", { ids })
    return response.data
  },

  async updateMany(ids: number[], changes: { category_id?: number | null; account?: string | null }): Promise<BulkResult> {
    const response = await api.post<BulkResult>("/transactions/actions/update", { ids, ...changes })
    return response.data
  },

  async payMany(ids: number[]): Promise<BulkResult> {
    const response = await api.post<BulkResult>("/transactions/actions/pay", { ids })
    return response.data
  },

  async repeatMany(ids: number[], months: number): Promise<BulkResult> {
    const response = await api.post<BulkResult>("/transactions/actions/repeat", { ids, months })
    return response.data
  },

  async undo(undoId: number): Promise<void> {
    await api.post(`/transactions/undo/${undoId}`)
  },

  async exportFile(ids: number[], format: ExportFormat): Promise<Blob> {
    const response = await api.post<Blob>("/transactions/export", { ids, format }, { responseType: "blob" })
    return response.data
  },

  async predictCategory(description: string): Promise<TransactionPredictResult> {
    const response = await api.post<TransactionPredictResult>(
      "/transactions/predict-category",
      { description }
    )
    return response.data
  },

  async createBulk(payload: TransactionBulkCreate): Promise<TransactionRead[]> {
    const response = await api.post<TransactionRead[]>("/transactions/bulk", payload)
    return response.data
  },

  async clearAll(): Promise<BulkResult> {
    const response = await api.delete<BulkResult>("/transactions/clear-all")
    return response.data
  },

  async getCalendar(month: number, year: number): Promise<TransactionRead[]> {
    const response = await api.get<TransactionRead[]>("/transactions/calendar", {
      params: { month, year }
    })
    return response.data
  },
}

// ============================================================
// API de Categorias
// ============================================================

export const categoriesApi = {
  async list(): Promise<CategoryRead[]> {
    const response = await api.get<CategoryRead[]>("/categories")
    return response.data
  },

  async create(payload: CategoryCreate): Promise<CategoryRead> {
    const response = await api.post<CategoryRead>("/categories", payload)
    return response.data
  },

  async update(id: number, payload: CategoryUpdate): Promise<CategoryRead> {
    const response = await api.patch<CategoryRead>(`/categories/${id}`, payload)
    return response.data
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/categories/${id}`)
  },
}

if (import.meta.env.DEV) {
  // @ts-expect-error - helper só de desenvolvimento
  window.__api = { transactionsApi, categoriesApi }
}

// ============================================================
// API do Dashboard
// ============================================================

export const dashboardApi = {
  async getSummary(month?: number, year?: number): Promise<DashboardSummary> {
    const response = await api.get<DashboardSummary>("/dashboard/summary", {
      params: { month, year }
    })
    return response.data
  },
  
  async getWealth(year: number): Promise<AnnualWealthSummary> {
    const response = await api.get<AnnualWealthSummary>("/dashboard/wealth", {
      params: { year },
    })
    return response.data
  },

  async getProjection(): Promise<ProjectionResponse> {
    const response = await api.get<ProjectionResponse>("/dashboard/projection")
    return response.data
  },

}

export const budgetsApi = {
  async getOverview(month: number, year: number): Promise<BudgetOverview> {
    const response = await api.get<BudgetOverview>("/budgets", { params: { month, year } })
    return response.data
  },

  async setLimit(categoryId: number, monthly_limit: string): Promise<void> {
    await api.put(`/budgets/${categoryId}`, { monthly_limit })
  },

  async removeLimit(categoryId: number): Promise<void> {
    await api.delete(`/budgets/${categoryId}`)
  },
}

export const simulationsApi = {
  async run(payload: SimulationRequest): Promise<SimulationResponse> {
    const response = await api.post<SimulationResponse>("/simulations", payload)
    return response.data
  },

  async getSuggestions(): Promise<CutSuggestion[]> {
    const response = await api.get<CutSuggestion[]>("/simulations/suggestions")
    return response.data
  },
}

function readAsBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result).split(",")[1] ?? "")
    reader.onerror = () => reject(new Error(`Não foi possível ler ${file.name}`))
    reader.readAsDataURL(file)
  })
}

export const importsApi = {
  async preview(files: File[]): Promise<StatementPreview> {
    const payload = await Promise.all(
      files.map(async (file) => ({ name: file.name, content: await readAsBase64(file) })),
    )
    const response = await api.post<StatementPreview>("/imports/preview", { files: payload })
    return response.data
  },

  async pdfLayout(file: File): Promise<string> {
    const payload = { name: file.name, content: await readAsBase64(file) }
    const response = await api.post<{ layout: string }>("/imports/pdf-layout", payload)
    return response.data.layout
  },

  async confirm(items: ImportItem[], openings: Opening[]): Promise<ImportResult> {
    const response = await api.post<ImportResult>("/imports", { items, openings })
    return response.data
  },

  async listOpenings(): Promise<Opening[]> {
    const response = await api.get<Opening[]>("/imports/openings")
    return response.data
  },

  async deleteOpening(accountId: string): Promise<void> {
    await api.delete(`/imports/openings/${accountId}`)
  },
}

export const organizeApi = {
  async getOverview(): Promise<OrganizeOverview> {
    const response = await api.get<OrganizeOverview>("/organize")
    return response.data
  },

  async categorize(transaction_ids: number[], category_id: number): Promise<void> {
    await api.post("/organize/categories", { transaction_ids, category_id })
  },

  async addOwnName(name: string): Promise<void> {
    await api.post("/organize/own-names", { name })
  },

  async deleteOwnName(name: string): Promise<void> {
    await api.delete(`/organize/own-names/${encodeURIComponent(name)}`)
  },

  async setCash(amount: string): Promise<void> {
    await api.put("/organize/cash", { amount })
  },
}

export const balanceApi = {
  async get(): Promise<BalanceSheet> {
    const response = await api.get<BalanceSheet>("/balance")
    return response.data
  },

  async createItem(payload: BalanceItemWrite): Promise<void> {
    await api.post("/balance/items", payload)
  },

  async updateItem(id: number, payload: BalanceItemWrite): Promise<void> {
    await api.put(`/balance/items/${id}`, payload)
  },

  async deleteItem(id: number): Promise<void> {
    await api.delete(`/balance/items/${id}`)
  },
}

export const investmentsApi = {
  async list(): Promise<InvestmentListResult> {
    const response = await api.get<InvestmentRead[]>("/investments", { params: { limit: 1000 } })
    const totalHeader = response.headers["x-total-count"]
    const total = totalHeader ? Number(totalHeader) : response.data.length
    return { items: response.data, total }
  },

  async aporte(payload: AporteCreate): Promise<void> {
    await api.post("/investments/aportes", payload)
  },

  async listEvents(id: number): Promise<InvestmentEvent[]> {
    const response = await api.get<InvestmentEvent[]>(`/investments/${id}/events`)
    return response.data
  },

  async addEvent(id: number, payload: EventCreate): Promise<void> {
    await api.post(`/investments/${id}/events`, payload)
  },

  async undoEvent(id: number, eventId: number): Promise<void> {
    await api.delete(`/investments/${id}/events/${eventId}`)
  },

  async update(id: number, payload: InvestmentUpdate): Promise<InvestmentRead> {
    const response = await api.patch<InvestmentRead>(`/investments/${id}`, payload)
    return response.data
  },

  async delete(id: number): Promise<void> {
    await api.delete(`/investments/${id}`)
  },
}

