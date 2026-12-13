import type { Priority, ProjectType, Source, Stage } from './types'

export interface StageMeta {
  key: Stage
  label: string
}

export const STAGES: StageMeta[] = [
  { key: 'new', label: 'New Inquiry' },
  { key: 'contacted', label: 'Contacted' },
  { key: 'qualified', label: 'Qualified' },
  { key: 'proposal', label: 'Proposal Sent' },
  { key: 'negotiation', label: 'Negotiation' },
  { key: 'won', label: 'Won' },
  { key: 'lost', label: 'Lost' },
]

export const STAGE_KEYS: Stage[] = STAGES.map((stage) => stage.key)

export const STAGE_LABELS: Record<Stage, string> = {
  new: 'New Inquiry',
  contacted: 'Contacted',
  qualified: 'Qualified',
  proposal: 'Proposal Sent',
  negotiation: 'Negotiation',
  won: 'Won',
  lost: 'Lost',
}

export const PROJECT_TYPES: { value: ProjectType; label: string }[] = [
  { value: 'landing-page', label: 'Landing Page' },
  { value: 'corporate-website', label: 'Corporate Website' },
  { value: 'ecommerce', label: 'E-commerce' },
  { value: 'web-app', label: 'Web App' },
  { value: 'redesign', label: 'Redesign' },
  { value: 'maintenance', label: 'Maintenance' },
  { value: 'other', label: 'Other' },
]

export const PROJECT_TYPE_LABELS: Record<ProjectType, string> =
  Object.fromEntries(PROJECT_TYPES.map((t) => [t.value, t.label])) as Record<
    ProjectType,
    string
  >

export const PRIORITIES: { value: Priority; label: string }[] = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
]

export const PRIORITY_LABELS: Record<Priority, string> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
}

export const SOURCES: { value: Source; label: string }[] = [
  { value: 'website', label: 'Website' },
  { value: 'referral', label: 'Referral' },
  { value: 'social', label: 'Social' },
  { value: 'email', label: 'Email' },
  { value: 'cold-outreach', label: 'Cold Outreach' },
  { value: 'google-maps', label: 'Google Maps' },
  { value: 'upsto', label: 'Upsto' },
  { value: 'other', label: 'Other' },
]

export const SOURCE_LABELS: Record<Source, string> = Object.fromEntries(
  SOURCES.map((s) => [s.value, s.label]),
) as Record<Source, string>

export const DEFAULT_PROJECT_TYPE: ProjectType = 'landing-page'
export const DEFAULT_SOURCE: Source = 'website'
export const DEFAULT_PRIORITY: Priority = 'medium'
export const DEFAULT_STAGE: Stage = 'new'
