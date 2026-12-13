import type { Lead } from './types'

export type EmailFilter = 'all' | 'seen' | 'not_seen' | 'not_sent' | 'sent_not_seen' | 'failed'

export const EMAIL_FILTERS: { value: EmailFilter; label: string }[] = [
  { value: 'all', label: 'All leads' },
  { value: 'seen', label: 'Seen' },
  { value: 'not_seen', label: 'Not seen' },
  { value: 'not_sent', label: 'Not sent' },
  { value: 'sent_not_seen', label: 'Sent, not seen' },
  { value: 'failed', label: 'Failed' },
]

export function matchesEmailFilter(lead: Lead, filter: EmailFilter): boolean {
  switch (filter) {
    case 'seen':
      return lead.email_seen
    case 'not_seen':
      return !lead.email_seen
    case 'not_sent':
      return !lead.email_sent
    case 'sent_not_seen':
      return lead.email_sent && !lead.email_seen
    case 'failed':
      return lead.email_last_error !== ''
    default:
      return true
  }
}

export function matchesEmailSearch(lead: Lead, search: string): boolean {
  const query = search.trim().toLowerCase()
  if (!query) return true
  const haystack = [
    lead.business_name,
    lead.company_name,
    lead.contact_name,
    lead.email,
    lead.website,
    lead.phone,
    lead.business_address,
    lead.city,
    lead.business_category,
    lead.description,
  ]
    .join(' ')
    .toLowerCase()
  return haystack.includes(query)
}

export function filterEmailLeads(leads: Lead[], search: string, filter: EmailFilter): Lead[] {
  return leads.filter((lead) => matchesEmailFilter(lead, filter) && matchesEmailSearch(lead, search))
}

/** Unseen first, then seen; stable by id within each group. */
export function sortEmailLeads(leads: Lead[]): Lead[] {
  return [...leads].sort(
    (a, b) => Number(a.email_seen) - Number(b.email_seen) || a.id - b.id,
  )
}

export interface EmailStats {
  total: number
  withEmail: number
  seen: number
  notSeen: number
  notSent: number
  sentNotSeen: number
  failed: number
}

export function computeEmailStats(leads: Lead[]): EmailStats {
  return leads.reduce<EmailStats>(
    (stats, lead) => {
      stats.total += 1
      if (lead.email.trim()) stats.withEmail += 1
      if (lead.email_seen) stats.seen += 1
      else stats.notSeen += 1
      if (!lead.email_sent) stats.notSent += 1
      if (lead.email_sent && !lead.email_seen) stats.sentNotSeen += 1
      if (lead.email_last_error) stats.failed += 1
      return stats
    },
    { total: 0, withEmail: 0, seen: 0, notSeen: 0, notSent: 0, sentNotSeen: 0, failed: 0 },
  )
}
