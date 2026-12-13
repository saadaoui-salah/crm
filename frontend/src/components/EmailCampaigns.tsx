import { useCallback, useEffect, useMemo, useState } from 'react'
import { toast } from 'sonner'
import {
  AlertTriangle,
  Ban,
  Eye,
  Mail,
  MailCheck,
  MailX,
  Search,
  Send,
  Users,
} from 'lucide-react'
import type { Lead } from '@/lib/types'
import {
  api,
  getErrorMessage,
  type EmailTemplate,
} from '@/lib/api'
import {
  computeEmailStats,
  EMAIL_FILTERS,
  filterEmailLeads,
  sortEmailLeads,
  type EmailFilter,
} from '@/lib/email'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { EmailCampaignTable } from '@/components/EmailCampaignTable'
import { EmailSendDialog, type EmailScope } from '@/components/EmailSendDialog'

const PAGE_SIZE = 25

export interface EmailCampaignsProps {
  leads: Lead[]
  loading: boolean
  error: string | null
  onRefresh: () => void | Promise<void>
}

interface DialogState {
  open: boolean
  mode: 'preview' | 'send'
  scope: EmailScope
  scopeLabel: string
}

export function EmailCampaigns({ leads, loading, error, onRefresh }: EmailCampaignsProps) {
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState<EmailFilter>('all')
  const [page, setPage] = useState(0)
  const [selected, setSelected] = useState<Set<number>>(new Set())
  const [templates, setTemplates] = useState<EmailTemplate[]>([])
  const [templateId, setTemplateId] = useState<number | null>(null)
  const [templatesError, setTemplatesError] = useState<string | null>(null)
  const [templatesReloadKey, setTemplatesReloadKey] = useState(0)
  const [limit, setLimit] = useState(100)
  const [onlyNotSeen, setOnlyNotSeen] = useState(true)
  const [onlyUnsent, setOnlyUnsent] = useState(true)
  const [dialog, setDialog] = useState<DialogState | null>(null)

  useEffect(() => {
    let cancelled = false
    setTemplatesError(null)
    api
      .listEmailTemplates()
      .then((list) => {
        if (cancelled) return
        setTemplates(list)
        setTemplateId((current) => current ?? list[0]?.id ?? null)
      })
      .catch((err) => {
        if (!cancelled) setTemplatesError(getErrorMessage(err))
      })
    return () => {
      cancelled = true
    }
  }, [templatesReloadKey])

  const filtered = useMemo(
    () => sortEmailLeads(filterEmailLeads(leads, search, filter)),
    [leads, search, filter],
  )
  const stats = useMemo(() => computeEmailStats(leads), [leads])
  const pageCount = Math.ceil(filtered.length / PAGE_SIZE)
  const safePage = Math.min(page, Math.max(0, pageCount - 1))
  const pageStart = safePage * PAGE_SIZE
  const pageLeads = filtered.slice(pageStart, pageStart + PAGE_SIZE)
  const pageEnd = Math.min(filtered.length, pageStart + PAGE_SIZE)
  const templateName = templates.find((template) => template.id === templateId)?.name ?? ''

  const toggleSelected = useCallback((id: number) => {
    setSelected((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }, [])

  function togglePage(checked: boolean) {
    setSelected((current) => {
      const next = new Set(current)
      for (const lead of pageLeads) {
        if (checked) next.add(lead.id)
        else next.delete(lead.id)
      }
      return next
    })
  }

  function openDialog(mode: 'preview' | 'send', scope: 'selected' | 'filtered') {
    if (!templateId) {
      toast.error('Choose an email template first.')
      return
    }
    let payload: EmailScope
    let label: string
    if (scope === 'selected') {
      if (selected.size === 0) {
        toast.error('Select at least one lead.')
        return
      }
      payload = { selection: 'selected', lead_ids: [...selected] }
      label = `${selected.size.toLocaleString()} selected lead${selected.size === 1 ? '' : 's'}`
    } else {
      if (filtered.length === 0) {
        toast.error('No leads match the current filters.')
        return
      }
      if (filtered.length === leads.length) {
        payload = { selection: 'all' }
        label = `All ${leads.length.toLocaleString()} leads`
      } else {
        payload = { selection: 'selected', lead_ids: filtered.map((lead) => lead.id) }
        label = `${filtered.length.toLocaleString()} filtered lead${filtered.length === 1 ? '' : 's'}`
      }
    }
    setDialog({ open: true, mode, scope: payload, scopeLabel: label })
  }

  async function handleDialogCompleted() {
    setSelected(new Set())
    await onRefresh()
  }

  const statCards = [
    { label: 'Total', value: stats.total, hint: 'All leads', icon: Users },
    { label: 'With email', value: stats.withEmail, hint: 'Sendable', icon: Mail },
    { label: 'Seen', value: stats.seen, hint: 'Opened', icon: MailCheck },
    { label: 'Not seen', value: stats.notSeen, hint: 'No open recorded', icon: MailX },
    { label: 'Not sent', value: stats.notSent, hint: 'Never emailed', icon: Ban },
    { label: 'Sent, not seen', value: stats.sentNotSeen, hint: 'Awaiting open', icon: Send },
    { label: 'Failed', value: stats.failed, hint: 'Last error', icon: AlertTriangle },
  ]

  const initialLoading = loading && leads.length === 0

  if (initialLoading) {
    return (
      <div className="space-y-5">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
          {Array.from({ length: 7 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    )
  }

  if (error && leads.length === 0) {
    return (
      <div className="rounded-xl border border-destructive/30 bg-destructive/10 p-8 text-center">
        <p className="text-sm font-medium text-destructive">Couldn’t load leads</p>
        <p className="mt-1 text-sm text-muted-foreground">{error}</p>
        <Button variant="outline" size="sm" className="mt-4" onClick={() => void onRefresh()}>
          Retry
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Email Campaigns</h1>
          <p className="text-sm text-muted-foreground">
            Track seen / not seen and send template emails in bulk.
          </p>
        </div>
        <Badge variant="outline">Open tracking via 1×1 pixel</Badge>
      </div>

      {error && (
        <div className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          Refresh failed: {error}
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        {statCards.map(({ label, value, hint, icon: Icon }) => (
          <Card key={label} size="sm">
            <CardHeader className="flex flex-row items-center justify-between gap-2 pb-1">
              <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
              <Icon className="size-4 shrink-0 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <p className="truncate text-xl font-semibold tabular-nums">
                {value.toLocaleString()}
              </p>
              <p className="mt-0.5 text-xs text-muted-foreground">{hint}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="space-y-3 rounded-xl border bg-card p-3">
        <div className="flex flex-wrap items-end gap-2">
          <div className="relative min-w-56 flex-1">
            <Search className="absolute top-2.5 left-2.5 size-4 text-muted-foreground" />
            <Input
              value={search}
              onChange={(event) => {
                setSearch(event.target.value)
                setPage(0)
              }}
              placeholder="Search business, email, website…"
              aria-label="Search email leads"
              className="pl-8"
            />
          </div>
          <Select
            value={filter}
            onValueChange={(value) => {
              setFilter(value as EmailFilter)
              setPage(0)
            }}
          >
            <SelectTrigger className="w-44" aria-label="Email status">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {EMAIL_FILTERS.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select
            value={templateId ? String(templateId) : undefined}
            onValueChange={(value) => setTemplateId(Number(value))}
          >
            <SelectTrigger className="w-64" aria-label="Email template">
              <SelectValue placeholder="Choose template" />
            </SelectTrigger>
            <SelectContent>
              {templates.map((template) => (
                <SelectItem key={template.id} value={String(template.id)}>
                  {template.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <div className="flex items-center gap-2">
            <Label htmlFor="batch-limit" className="text-xs">
              Batch
            </Label>
            <Input
              id="batch-limit"
              type="number"
              min={1}
              max={500}
              value={limit}
              onChange={(event) => {
                const value = Number(event.target.value)
                setLimit(Number.isFinite(value) ? Math.min(500, Math.max(1, value)) : 1)
              }}
              className="w-20"
            />
          </div>
          <label className="flex h-9 items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="size-4 accent-primary"
              checked={onlyUnsent}
              onChange={(event) => setOnlyUnsent(event.target.checked)}
            />
            Skip sent
          </label>
          <label className="flex h-9 items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="size-4 accent-primary"
              checked={onlyNotSeen}
              onChange={(event) => setOnlyNotSeen(event.target.checked)}
            />
            Skip seen
          </label>
        </div>

        {templatesError && (
          <div className="flex flex-wrap items-center gap-2 text-sm text-destructive">
            Couldn’t load templates: {templatesError}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setTemplatesReloadKey((value) => value + 1)}
            >
              Retry
            </Button>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-2 border-t pt-3">
          <p className="text-xs text-muted-foreground">
            {selected.size.toLocaleString()} selected
          </p>
          <Button
            size="sm"
            variant="outline"
            onClick={() => openDialog('preview', 'filtered')}
            disabled={!templateId || filtered.length === 0}
          >
            <Eye />
            Preview filtered
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => openDialog('send', 'selected')}
            disabled={!templateId || selected.size === 0}
          >
            <Send />
            Send selected
          </Button>
          <Button
            size="sm"
            onClick={() => openDialog('send', 'filtered')}
            disabled={!templateId || filtered.length === 0}
          >
            <Send />
            Send filtered
          </Button>
          {selected.size > 0 && (
            <Button size="sm" variant="ghost" onClick={() => setSelected(new Set())}>
              Clear selection
            </Button>
          )}
        </div>
      </div>

      <EmailCampaignTable
        leads={pageLeads}
        selectedIds={selected}
        onToggle={toggleSelected}
        onTogglePage={togglePage}
        page={safePage}
        pageCount={pageCount}
        pageStart={pageStart}
        pageEnd={pageEnd}
        total={filtered.length}
        onPageChange={setPage}
      />

      {dialog && (
        <EmailSendDialog
          open={dialog.open}
          onOpenChange={(open) => setDialog((current) => (current ? { ...current, open } : null))}
          mode={dialog.mode}
          scope={dialog.scope}
          scopeLabel={dialog.scopeLabel}
          templateId={templateId}
          templateName={templateName}
          onlyNotSeen={onlyNotSeen}
          onlyUnsent={onlyUnsent}
          limit={limit}
          onCompleted={handleDialogCompleted}
        />
      )}
    </div>
  )
}
