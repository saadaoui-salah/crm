import { useEffect, useRef } from 'react'
import type { Lead } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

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

function Cell({ value }: { value: string }) {
  return value ? (
    <span className="block truncate">{value}</span>
  ) : (
    <span className="text-muted-foreground">—</span>
  )
}

export interface LeadPoolTableProps {
  leads: Lead[]
  loading: boolean
  selectedIds: Set<number>
  onToggle: (id: number) => void
  onTogglePage: (checked: boolean) => void
  page: number
  pageCount: number
  total: number
  onPageChange: (page: number) => void
}

export function LeadPoolTable({
  leads,
  loading,
  selectedIds,
  onToggle,
  onTogglePage,
  page,
  pageCount,
  total,
  onPageChange,
}: LeadPoolTableProps) {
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
              <th className="px-3 py-2.5 font-medium">Contact</th>
              <th className="px-3 py-2.5 font-medium">Business</th>
              <th className="px-3 py-2.5 font-medium">Category</th>
              <th className="px-3 py-2.5 font-medium">Email</th>
              <th className="px-3 py-2.5 font-medium">Phone</th>
              <th className="px-3 py-2.5 font-medium">Website</th>
              <th className="px-3 py-2.5 font-medium">City</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              Array.from({ length: 8 }).map((_, index) => (
                <tr key={index} className="border-b last:border-0">
                  <td colSpan={8} className="px-3 py-2.5">
                    <Skeleton className="h-6 w-full" />
                  </td>
                </tr>
              ))
            ) : leads.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-3 py-10 text-center text-muted-foreground">
                  No leads match these filters.
                </td>
              </tr>
            ) : (
              leads.map((lead) => {
                const name = lead.contact_name || lead.business_name || 'Unnamed lead'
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
                    <td className="max-w-44 px-3 py-2.5 align-top">
                      <p className="truncate font-medium">{lead.contact_name || '—'}</p>
                    </td>
                    <td className="max-w-52 px-3 py-2.5 align-top">
                      <p className="truncate">{lead.business_name || '—'}</p>
                    </td>
                    <td className="px-3 py-2.5 align-top">
                      <Cell value={lead.business_category} />
                    </td>
                    <td className="max-w-52 px-3 py-2.5 align-top">
                      {lead.email ? (
                        <a href={`mailto:${lead.email}`} className="block truncate hover:underline">
                          {lead.email}
                        </a>
                      ) : (
                        <span className="text-muted-foreground">—</span>
                      )}
                    </td>
                    <td className="max-w-40 px-3 py-2.5 align-top">
                      <Cell value={lead.phone} />
                    </td>
                    <td className="max-w-52 px-3 py-2.5 align-top">
                      {lead.website ? (
                        <a
                          href={
                            /^https?:\/\//i.test(lead.website)
                              ? lead.website
                              : `https://${lead.website}`
                          }
                          target="_blank"
                          rel="noreferrer noopener"
                          className="block truncate hover:underline"
                        >
                          {lead.website}
                        </a>
                      ) : (
                        <span className="text-muted-foreground">—</span>
                      )}
                    </td>
                    <td className="max-w-40 px-3 py-2.5 align-top">
                      <Cell value={lead.city} />
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground" aria-live="polite">
          {total.toLocaleString()} lead{total === 1 ? '' : 's'} · Page{' '}
          {pageCount === 0 ? 0 : page + 1} of {pageCount}
        </p>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={page === 0 || loading}
            onClick={() => onPageChange(page - 1)}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={pageCount === 0 || page >= pageCount - 1 || loading}
            onClick={() => onPageChange(page + 1)}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  )
}
