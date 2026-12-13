import type {
  Lead,
  LeadInput,
  LeadPatch,
  ScraperDefinition,
  ScraperRun,
  SendJob,
  Signature,
  Stage,
  StageInput,
} from './types'

const DEFAULT_API_BASE_URL = 'http://localhost:8000/api'

const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? '').toString().trim()
const API_BASE_URL = (configuredBaseUrl || DEFAULT_API_BASE_URL).replace(/\/+$/, '')

export class ApiError extends Error {
  status: number | null

  constructor(message: string, status: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** Lead ids grouped by stage id, e.g. { 3: [12, 7], 4: [9] }. */
export type StagesMap = Record<number, number[]>

export interface EmailTemplate {
  id: number
  name: string
  subject: string
  body: string
  created_at: string
  updated_at: string
}

export interface EmailTemplateInput {
  name: string
  subject: string
  body: string
}

export interface BulkEmailSummary {
  requested: number
  no_email: number
  invalid_email: number
  already_seen: number
  already_sent: number
  duplicate_email: number
  eligible: number
  batch: number
  truncated: boolean
  sent?: number
  failed?: number
  skipped?: number
}

export interface BulkEmailRecipient {
  lead_id: number
  email: string
  name: string
}

export interface BulkEmailPreview {
  lead_id: number
  email: string
  subject: string
  body: string
}

export interface BulkEmailDryRun {
  dry_run: true
  summary: BulkEmailSummary
  recipients: BulkEmailRecipient[]
  preview: BulkEmailPreview[]
}

/** Non-dry-run response: the batch runs in the background (contract v2). */
export interface BulkEmailSendResponse {
  dry_run: false
  job_id: number | string
  total: number
  state: 'running'
}

export interface BulkEmailPayload {
  template_id: number
  selection: 'selected' | 'all'
  lead_ids?: number[]
  only_not_seen: boolean
  only_unsent: boolean
  limit: number
  dry_run: boolean
  /** Seconds to wait between sends, 0–3600 (backend default 5). */
  delay_seconds?: number
}

export function emptyStagesMap(stageIds: readonly number[]): StagesMap {
  const map: StagesMap = {}
  for (const id of stageIds) map[id] = []
  return map
}

function collectMessages(value: unknown, prefix = ''): string[] {
  if (value == null) return []
  if (typeof value === 'string') return [prefix ? `${prefix}: ${value}` : value]
  if (Array.isArray(value)) {
    return value.flatMap((entry) => collectMessages(entry, prefix))
  }
  if (typeof value === 'object') {
    const messages: string[] = []
    for (const [key, entry] of Object.entries(value as Record<string, unknown>)) {
      const fieldPrefix = key === 'detail' || key === 'non_field_errors' ? prefix : key
      if (key === 'detail' && typeof entry === 'string') messages.push(entry)
      else messages.push(...collectMessages(entry, fieldPrefix))
    }
    return messages
  }
  return [prefix ? `${prefix}: ${String(value)}` : String(value)]
}

function extractErrorMessage(body: unknown, fallback: string): string {
  const messages = collectMessages(body).filter(Boolean)
  return messages.length > 0 ? messages.join('\n') : fallback
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response
  const isFormData = init.body instanceof FormData
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        // Let fetch set the multipart boundary for FormData uploads.
        ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
        ...(init.headers ?? {}),
      },
    })
  } catch {
    throw new ApiError('Unable to reach the server. Check that the backend is running.')
  }

  if (response.status === 204) return undefined as T

  const text = await response.text()
  let body: unknown = null
  if (text) {
    try {
      body = JSON.parse(text)
    } catch {
      body = text
    }
  }

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(body, `Request failed with status ${response.status}.`),
      response.status,
    )
  }

  return body as T
}

export interface LeadPoolPage {
  count: number
  results: Lead[]
}

export interface LeadPoolParams {
  page?: number
  page_size?: number
  category?: string
  has_email?: boolean
  has_website?: boolean
  has_phone?: boolean
  search?: string
}

export interface LeadImportJob {
  state: 'running' | 'finished' | 'failed'
  file_name: string
  processed: number
  created: number
  skipped: number
  errors: string[]
}

function poolQuery(params: LeadPoolParams): string {
  const query = new URLSearchParams()
  if (params.page != null) query.set('page', String(params.page))
  if (params.page_size != null) query.set('page_size', String(params.page_size))
  if (params.category) query.set('category', params.category)
  if (params.has_email) query.set('has_email', 'true')
  if (params.has_website) query.set('has_website', 'true')
  if (params.has_phone) query.set('has_phone', 'true')
  if (params.search) query.set('search', params.search)
  const suffix = query.toString()
  return suffix ? `?${suffix}` : ''
}

export const api = {
  listLeads(): Promise<Lead[]> {
    return request<Lead[]>('/leads/')
  },
  createLead(data: LeadInput): Promise<Lead> {
    return request<Lead>('/leads/', { method: 'POST', body: JSON.stringify(data) })
  },
  updateLead(id: number, data: LeadPatch): Promise<Lead> {
    return request<Lead>(`/leads/${id}/`, { method: 'PATCH', body: JSON.stringify(data) })
  },
  deleteLead(id: number): Promise<void> {
    return request<void>(`/leads/${id}/`, { method: 'DELETE' })
  },
  reorder(stages: StagesMap): Promise<void> {
    return request<void>('/leads/reorder/', {
      method: 'POST',
      body: JSON.stringify({ stages }),
    })
  },
  leads: {
    pool(params: LeadPoolParams): Promise<LeadPoolPage> {
      return request<LeadPoolPage>(`/leads/pool/${poolQuery(params)}`)
    },
    categories(): Promise<string[]> {
      return request<string[]>('/leads/categories/')
    },
    bulkMove(leadIds: number[], stage: number): Promise<{ updated: number }> {
      return request<{ updated: number }>('/leads/bulk-move/', {
        method: 'POST',
        body: JSON.stringify({ lead_ids: leadIds, stage }),
      })
    },
    importCsv(file: File): Promise<{ job_id: string; state: string }> {
      const form = new FormData()
      form.append('file', file)
      return request<{ job_id: string; state: string }>('/leads/import/', {
        method: 'POST',
        body: form,
      })
    },
    getImportJob(jobId: string): Promise<LeadImportJob> {
      return request<LeadImportJob>(`/leads/import-jobs/${jobId}/`)
    },
    async exportCsv(params: LeadPoolParams = {}): Promise<void> {
      const response = await fetch(`${API_BASE_URL}/leads/export/${poolQuery(params)}`)
      if (!response.ok) {
        throw new ApiError('Export failed. Check that the backend is running.', response.status)
      }
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'leads.csv'
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
    },
  },
  stages: {
    list(): Promise<Stage[]> {
      return request<Stage[]>('/stages/')
    },
    create(data: StageInput): Promise<Stage> {
      return request<Stage>('/stages/', { method: 'POST', body: JSON.stringify(data) })
    },
    update(id: number, data: Partial<StageInput>): Promise<Stage> {
      return request<Stage>(`/stages/${id}/`, { method: 'PATCH', body: JSON.stringify(data) })
    },
    remove(id: number): Promise<void> {
      return request<void>(`/stages/${id}/`, { method: 'DELETE' })
    },
    reorder(order: number[]): Promise<void> {
      return request<void>('/stages/reorder/', {
        method: 'POST',
        body: JSON.stringify({ order }),
      })
    },
  },
  listEmailTemplates(): Promise<EmailTemplate[]> {
    return request<EmailTemplate[]>('/email-templates/')
  },
  createEmailTemplate(data: EmailTemplateInput): Promise<EmailTemplate> {
    return request<EmailTemplate>('/email-templates/', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  },
  updateEmailTemplate(id: number, data: Partial<EmailTemplateInput>): Promise<EmailTemplate> {
    return request<EmailTemplate>(`/email-templates/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    })
  },
  deleteEmailTemplate(id: number): Promise<void> {
    return request<void>(`/email-templates/${id}/`, { method: 'DELETE' })
  },
  sendBulkEmail(
    payload: BulkEmailPayload,
  ): Promise<BulkEmailDryRun | BulkEmailSendResponse> {
    return request<BulkEmailDryRun | BulkEmailSendResponse>('/email/send-bulk/', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  // implemented by feature agent
  sendJob: {
    get(jobId: number | string): Promise<SendJob> {
      return request<SendJob>(`/email/send-jobs/${jobId}/`)
    },
  },
  // implemented by feature agent
  scrapers: {
    list(): Promise<{ scrapers: ScraperDefinition[] }> {
      return request<{ scrapers: ScraperDefinition[] }>('/scrapers/')
    },
    run(id: number, args: Record<string, unknown>): Promise<{ run_id: number; status: string }> {
      return request<{ run_id: number; status: string }>(`/scrapers/${id}/run/`, {
        method: 'POST',
        body: JSON.stringify({ args }),
      })
    },
    listRuns(): Promise<ScraperRun[]> {
      return request<ScraperRun[]>('/scrapers/runs/')
    },
    getRun(id: number): Promise<ScraperRun> {
      return request<ScraperRun>(`/scrapers/runs/${id}/`)
    },
    stopRun(runId: number): Promise<void> {
      return request<void>(`/scrapers/runs/${runId}/stop/`, { method: 'POST' })
    },
  },
  // implemented by feature agent
  signature: {
    get(): Promise<Signature> {
      return request<Signature>('/signature/')
    },
    update(data: Signature): Promise<Signature> {
      return request<Signature>('/signature/', { method: 'PUT', body: JSON.stringify(data) })
    },
    /** Returns the rendered signature as an HTML string (backend responds text/html). */
    preview(): Promise<string> {
      return request<string>('/signature/preview/')
    },
    upload(asset: File, kind: 'portrait' | 'logo'): Promise<{ asset_url: string }> {
      const form = new FormData()
      form.append('asset', asset)
      return request<{ asset_url: string }>(`/signature/upload/?kind=${kind}`, {
        method: 'POST',
        body: form,
      })
    },
  },
}

export function getErrorMessage(err: unknown): string {
  if (err instanceof Error) return err.message
  if (typeof err === 'string') return err
  return 'Something went wrong. Please try again.'
}
