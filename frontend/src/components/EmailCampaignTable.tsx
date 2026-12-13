import { useEffect, useRef } from 'react'
import type { Lead } from '@/lib/types'
import { formatDateTime } from '@/lib/format'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'

const STATUS_CLASSES: Record<string, string> = {
  seen:
    'border-emerald-200 bg-emerald-100 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300',
  sent:
    'border-sky-200 bg-sky-100 text-sky-700 dark:border-sky-900 dark:bg-sky-950 dark:text-sky-300',
  failed:
    'border-red-200 bg-red-100 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300',
  not_sent: 'text-muted-foreground',
}

const STATUS_LABELS: Record<string, string> = {
  seen: 'Seen',
  sent: 'Sent, not seen',
  failed: 'Failed',
  not_sent: 'Not sent',
}

function PageCheckbox({
  checked,
  indeterminate,
  onChange,
}: {
  checked: boolean
  indeterminate: boolean
  onChange: (checked: boolean) => void
}) {
  const ref = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (ref.current) ref.current.indeterminate = indeterminate
  }, [indeterminate])
  return (
    <input
      ref={ref}
      type="checkbox"
      className="size-4 accent-primary"
      aria-label="Select current page"
      checked={checked}
      onChange={(event) => onChange(event.target.checked)}
    />
  )
}

export interface EmailCampaignTableProps {
  leads: Lead[]
  selectedIds: Set<number>
  onToggle: (id: number) => void
  onTogglePage: (checked: boolean) => void
  page: number
  pageCount: number
  pageStart: number
  pageEnd: number
  total: number
  onPageChange: (page: number) => void
}

export function EmailCampaignTable({
  leads,
  selectedIds,
  onToggle,
  onTogglePage,
  page,
  pageCount,
  pageStart,
  pageEnd,
  total,
  onPageChange,
}: EmailCampaignTableProps) {
  const pageSelected = leads.length > 0 && leads.every((lead) => selectedIds.has(lead.id))
  const pageSome = leads.some((lead) => selectedIds.has(lead.id))

  return (
    <div className="space-y-3">
      <div className="overflow-x-auto rounded-xl border bg-card">
        <table className="w-full min-w-[980px] text-sm">
          <thead className="border-b bg-muted/40 text-left text-xs text-muted-foreground">
            <tr>
              <th className="w-10 px-3 py-2.5">
                <PageCheckbox
                  checked={pageSelected}
                  indeterminate={!pageSelected && pageSome}
                  onChange={onTogglePage}
                />
              </th>
              <th className="px-3 py-2.5 font-medium">Business</th>
              <th className="px-3 py-2.5 font-medium">Email</th>
              <th className="px-3 py-2.5 font-medium">Category</th>
              <th className="px-3 py-2.5 font-medium">Status</th>
              <th className="px-3 py-2.5 font-medium">Sent</th>
              <th className="px-3 py-2.5 font-medium">Seen</th>
              <th className="px-3 py-2.5 font-medium">Last error</th>
            </tr>
          </thead>
          <tbody>
            {leads.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-3 py-10 text-center text-muted-foreground">
                  No leads match these filters.
                </td>
              </tr>
            ) : (
              leads.map((lead) => {
                const status = lead.email_status
                const name = lead.business_name || lead.contact_name || 'Unnamed business'
                return (
                  <tr key={lead.id} className="border-b last:border-0 hover:bg-muted/30">
                    <td className="px-3 py-2.5 align-top">
                      <input
                        type="checkbox"
                        className="mt-0.5 size-4 accent-primary"
                        aria-label={`Select ${name}`}
                        checked={selectedIds.has(lead.id)}
                        onChange={() => onToggle(lead.id)}
                      />
                    </td>
                    <td className="max-w-64 px-3 py-2.5 align-top">
                      <p className="truncate font-medium">{name}</p>
                      <p className="truncate text-xs text-muted-foreground">
                        {lead.contact_name !== name
                          ? lead.contact_name
                          : lead.job_title || lead.business_category}
                      </p>
                    </td>
                    <td className="max-w-56 px-3 py-2.5 align-top">
                      {lead.email ? (
                        <a href={`mailto:${lead.email}`} className="block truncate hover:underline">
                          {lead.email}
                        </a>
                      ) : (
                        <span className="text-muted-foreground">No email</span>
                      )}
                      {lead.website && (
                        <a
                          href={/^https?:\/\//i.test(lead.website) ? lead.website : `https://${lead.website}`}
                          target="_blank"
                          rel="noreferrer noopener"
                          className="block max-w-56 truncate text-xs text-muted-foreground hover:underline"
                        >
                          {lead.website}
                        </a>
                      )}
                    </td>
                    <td className="px-3 py-2.5 align-top">
                      <Badge variant="outline">{lead.business_category || '—'}</Badge>
                    </td>
                    <td className="px-3 py-2.5 align-top">
                      <Badge variant="outline" className={STATUS_CLASSES[status] ?? ''}>
                        {STATUS_LABELS[status] ?? status}
                      </Badge>
                      {lead.email_open_count > 0 && (
                        <p className="mt-1 text-xs text-muted-foreground">
                          {lead.email_open_count} opens
                        </p>
                      )}
                    </td>
                    <td className="px-3 py-2.5 align-top text-xs text-muted-foreground">
                      {formatDateTime(lead.email_sent_at)}
                    </td>
                    <td className="px-3 py-2.5 align-top text-xs text-muted-foreground">
                      {formatDateTime(lead.email_seen_at)}
                    </td>
                    <td className="max-w-56 px-3 py-2.5 align-top text-xs text-destructive">
                      <span className="line-clamp-2" title={lead.email_last_error}>
                        {lead.email_last_error || '—'}
                      </span>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          {total === 0 ? '0 leads' : `${pageStart + 1}–${pageEnd} of ${total.toLocaleString()} leads`}
        </p>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={page === 0}
            onClick={() => onPageChange(page - 1)}
          >
            Previous
          </Button>
          <span className="text-xs text-muted-foreground" aria-live="polite">
            {pageCount === 0 ? 0 : page + 1} / {pageCount}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={pageCount === 0 || page >= pageCount - 1}
            onClick={() => onPageChange(page + 1)}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  )
}
