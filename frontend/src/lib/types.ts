export const STAGES = [
  'new',
  'contacted',
  'qualified',
  'proposal',
  'negotiation',
  'won',
  'lost',
] as const
export type Stage = (typeof STAGES)[number]

export const STAGE_LABELS: Record<Stage, string> = {
  new: 'New Inquiry',
  contacted: 'Contacted',
  qualified: 'Qualified',
  proposal: 'Proposal Sent',
  negotiation: 'Negotiation',
  won: 'Won',
  lost: 'Lost',
}

export const PROJECT_TYPES = [
  'landing-page',
  'corporate-website',
  'ecommerce',
  'web-app',
  'redesign',
  'maintenance',
  'other',
] as const
export type ProjectType = (typeof PROJECT_TYPES)[number]

export const PROJECT_TYPE_LABELS: Record<ProjectType, string> = {
  'landing-page': 'Landing Page',
  'corporate-website': 'Corporate Website',
  ecommerce: 'E-commerce',
  'web-app': 'Web App',
  redesign: 'Redesign',
  maintenance: 'Maintenance',
  other: 'Other',
}

export const PRIORITIES = ['low', 'medium', 'high'] as const
export type Priority = (typeof PRIORITIES)[number]

export const PRIORITY_LABELS: Record<Priority, string> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
}

export const SOURCES = [
  'website',
  'referral',
  'social',
  'email',
  'cold-outreach',
  'google-maps',
  'upsto',
  'other',
] as const
export type Source = (typeof SOURCES)[number]

export const SOURCE_LABELS: Record<Source, string> = {
  website: 'Website',
  referral: 'Referral',
  social: 'Social Media',
  email: 'Email',
  'cold-outreach': 'Cold Outreach',
  'google-maps': 'Google Maps',
  upsto: 'Upsto',
  other: 'Other',
}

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
  contact_name: string
  email: string
  phone: string
  company: string
  project_title: string
  project_type: ProjectType
  budget: number
  source: Source
  priority: Priority
  stage: Stage
  order: number
  notes: string
  due_date: string | null
  created_at: string
  updated_at: string
  business_name: string
  google_maps_url: string
  website: string
  address: string
  rating: number | null
  reviews_count: number | null
  business_category: string
  email_sent: boolean
  email_seen: boolean
  email_sent_at: string | null
  email_seen_at: string | null
  email_last_template: string
  email_last_error: string
  email_tracking_token: string
  email_status: EmailStatus
  email_send_count: number
  email_open_count: number
  email_message_id: string
  email_thread_id: string
}

/** Writable fields accepted by POST /api/leads/ and PATCH /api/leads/<id>/. */
export interface LeadInput {
  contact_name: string
  project_title: string
  email: string
  phone: string
  company: string
  business_name: string
  project_type: ProjectType
  budget: number
  source: Source
  priority: Priority
  stage: Stage
  notes: string
  due_date: string | null
  google_maps_url: string
  website: string
  address: string
  rating: number | null
  reviews_count: number | null
  business_category: string
}

export type LeadPatch = Partial<LeadInput>

export function isStage(value: string): value is Stage {
  return (STAGES as readonly string[]).includes(value)
}
