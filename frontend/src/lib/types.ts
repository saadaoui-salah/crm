/** A pipeline stage row from GET /api/stages/. */
export interface Stage {
  id: number
  name: string
  color: string
  position: number
  lead_count?: number
}

/** Writable payload for POST /api/stages/ and PATCH /api/stages/<id>/. */
export interface StageInput {
  name: string
  color?: string
}

export type ContactType = '' | 'owner' | 'founder' | 'manager' | 'employee'

export const EMAIL_STATUSES = ['not_sent', 'sent', 'seen', 'failed'] as const
export type EmailStatus = (typeof EMAIL_STATUSES)[number]

export const EMAIL_STATUS_LABELS: Record<EmailStatus, string> = {
  not_sent: 'Not sent',
  sent: 'Sent, not seen',
  seen: 'Seen',
  failed: 'Failed',
}

export interface Lead {
  id: number
  stage: number
  order: number
  // Contact
  contact_name: string
  job_title: string
  email: string
  phone: string
  linkedin_url: string
  contact_type: ContactType
  // Business
  business_name: string
  company_name: string
  website: string
  business_category: string
  description: string
  company_size: string
  business_address: string
  city: string
  state_region: string
  country: string
  postal_code: string
  // Email tracking (unchanged)
  email_sent: boolean
  email_seen: boolean
  email_sent_at: string | null
  email_seen_at: string | null
  email_last_template: string
  email_last_error: string
  email_send_count: number
  email_open_count: number
  email_status: EmailStatus
  created_at: string
  updated_at: string
}

/** Writable fields accepted by POST /api/leads/ and PATCH /api/leads/<id>/. */
export interface LeadInput {
  stage: number
  contact_name: string
  job_title: string
  email: string
  phone: string
  linkedin_url: string
  contact_type: ContactType
  business_name: string
  company_name: string
  website: string
  business_category: string
  description: string
  company_size: string
  business_address: string
  city: string
  state_region: string
  country: string
  postal_code: string
}

export type LeadPatch = Partial<LeadInput>

export interface ScraperArgSpec {
  name: string
  label: string
  default: string | number | boolean | null
  required: boolean
}

/** GET /api/scrapers/ entry. */
export interface ScraperDefinition {
  id: number
  name: string
  description: string
  args_spec: ScraperArgSpec[]
}

export type ScraperRunStatus = 'running' | 'finished' | 'failed' | 'stopped'

/** GET /api/scrapers/runs/ and GET /api/scrapers/runs/<id>/. */
export interface ScraperRun {
  id: number
  scraper_id: number
  scraper_name: string
  args: Record<string, unknown>
  status: ScraperRunStatus
  started_at: string
  finished_at: string | null
  exit_code: number | null
  log_tail: string
  /** Scraped items auto-detected from the log (detail endpoint only). */
  items?: Record<string, unknown>[]
}

/** Poll target for GET /api/email/send-jobs/<job_id>/. */
export interface SendJob {
  state: 'running' | 'done' | 'failed'
  sent: number
  failed: number
  total: number
  errors: string[]
}

/** GET /api/signature/ */
export interface Signature {
  name: string
  role: string
  company: string
  email: string
}
