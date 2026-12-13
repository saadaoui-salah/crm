import type { Lead, LeadInput, LeadPatch, Stage } from './types'
import { STAGES } from './types'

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

export type StagesMap = Record<Stage, number[]>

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

export interface BulkEmailResult {
  lead_id: number
  email: string
  status: 'sent' | 'failed' | 'skipped'
  message_id?: string
  error?: string
  reason?: string
}

export interface BulkEmailSendResponse {
  dry_run: false
  summary: BulkEmailSummary
  results: BulkEmailResult[]
}

export interface BulkEmailPayload {
  template_id: number
  selection: 'selected' | 'all'
  lead_ids?: number[]
  only_not_seen: boolean
  only_unsent: boolean
  limit: number
  dry_run: boolean
}

export function emptyStagesMap(): StagesMap {
  const map = {} as StagesMap
  for (const stage of STAGES) map[stage] = []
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
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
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
  reorder(stages: StagesMap): Promise<Lead[]> {
    return request<Lead[]>('/leads/reorder/', {
      method: 'POST',
      body: JSON.stringify({ stages }),
    })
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
}

export function getErrorMessage(err: unknown): string {
  if (err instanceof Error) return err.message
  if (typeof err === 'string') return err
  return 'Something went wrong. Please try again.'
}
