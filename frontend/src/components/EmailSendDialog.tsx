import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import {
  api,
  getErrorMessage,
  type BulkEmailDryRun,
  type BulkEmailSendResponse,
} from '@/lib/api'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Separator } from '@/components/ui/separator'

export type EmailScope = { selection: 'selected' | 'all'; lead_ids?: number[] }

const RESULT_CLASSES: Record<string, string> = {
  sent:
    'border-emerald-200 bg-emerald-100 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300',
  failed:
    'border-red-200 bg-red-100 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300',
  skipped: 'text-muted-foreground',
}

export interface EmailSendDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  mode: 'preview' | 'send'
  scope: EmailScope
  scopeLabel: string
  templateId: number | null
  templateName: string
  onlyNotSeen: boolean
  onlyUnsent: boolean
  limit: number
  onCompleted: () => void | Promise<void>
}

function SummaryGrid({ preview }: { preview: BulkEmailDryRun }) {
  const summary = preview.summary
  const items = [
    ['Requested', summary.requested],
    ['Eligible', summary.eligible],
    ['In batch', summary.batch],
    ['No email', summary.no_email],
    ['Already seen', summary.already_seen],
    ['Already sent', summary.already_sent],
    ['Duplicates', summary.duplicate_email],
  ] as const
  return (
    <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
      {items.map(([label, value]) => (
        <div key={label} className="rounded-lg border bg-muted/30 px-3 py-2">
          <p className="text-xs text-muted-foreground">{label}</p>
          <p className="text-lg font-semibold tabular-nums">{value.toLocaleString()}</p>
        </div>
      ))}
    </div>
  )
}

export function EmailSendDialog({
  open,
  onOpenChange,
  mode,
  scope,
  scopeLabel,
  templateId,
  templateName,
  onlyNotSeen,
  onlyUnsent,
  limit,
  onCompleted,
}: EmailSendDialogProps) {
  const [preview, setPreview] = useState<BulkEmailDryRun | null>(null)
  const [result, setResult] = useState<BulkEmailSendResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [sending, setSending] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    if (!open) return
    setPreview(null)
    setResult(null)
    setError(null)
    if (!templateId) {
      setError('Choose an email template first.')
      return
    }
    let cancelled = false
    setLoading(true)
    api
      .sendBulkEmail({
        template_id: templateId,
        ...scope,
        only_not_seen: onlyNotSeen,
        only_unsent: onlyUnsent,
        limit,
        dry_run: true,
      })
      .then((data) => {
        if (cancelled) return
        if (data.dry_run) setPreview(data)
      })
      .catch((err) => {
        if (!cancelled) setError(getErrorMessage(err))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [open, templateId, scope, onlyNotSeen, onlyUnsent, limit, reloadKey])

  async function handleSend() {
    if (!templateId || !preview || preview.summary.batch === 0) return
    setSending(true)
    setError(null)
    try {
      const data = await api.sendBulkEmail({
        template_id: templateId,
        ...scope,
        only_not_seen: onlyNotSeen,
        only_unsent: onlyUnsent,
        limit,
        dry_run: false,
      })
      if (!data.dry_run) {
        setResult(data)
        const { sent = 0, failed = 0 } = data.summary
        if (failed > 0) toast.warning(`Sent ${sent}, failed ${failed}.`)
        else toast.success(`Sent ${sent} email${sent === 1 ? '' : 's'}.`)
        await onCompleted()
      }
    } catch (err) {
      setError(getErrorMessage(err))
      toast.error(getErrorMessage(err))
    } finally {
      setSending(false)
    }
  }

  const title = result ? 'Batch result' : mode === 'send' ? 'Send email batch' : 'Preview email batch'
  const sendable = preview?.summary.batch ?? 0

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-3xl">
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>
            {scopeLabel} · Template: <span className="font-medium">{templateName}</span>
            {onlyNotSeen ? ' · Skipping leads already seen' : ' · Including leads already seen'}
            {onlyUnsent ? ' · Skipping already sent' : ' · Including already sent'}
            {` · Up to ${limit} per batch`}
          </DialogDescription>
        </DialogHeader>

        {loading && (
          <p className="rounded-lg border p-6 text-center text-sm text-muted-foreground">
            Preparing preview…
          </p>
        )}

        {error && (
          <div className="rounded-lg border border-destructive/30 bg-destructive/10 p-4 text-sm">
            <p className="font-medium text-destructive">Couldn’t prepare this batch</p>
            <p className="mt-1 whitespace-pre-wrap text-muted-foreground">{error}</p>
            <Button
              variant="outline"
              size="sm"
              className="mt-3"
              onClick={() => setReloadKey((value) => value + 1)}
            >
              Retry
            </Button>
          </div>
        )}

        {preview && !result && (
          <div className="space-y-4">
            <SummaryGrid preview={preview} />

            {preview.summary.truncated && (
              <p className="text-xs text-muted-foreground">
                More leads are eligible than the batch limit; only {preview.summary.batch} will be
                attempted. Increase the batch limit or send another batch afterwards.
              </p>
            )}

            {preview.summary.batch === 0 && (
              <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
                Nothing to send: no eligible leads remain with these options.
              </p>
            )}

            {preview.preview.length > 0 && (
              <div className="space-y-3">
                <div>
                  <p className="text-xs text-muted-foreground">Subject</p>
                  <p className="text-sm font-medium break-words">{preview.preview[0].subject}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Body preview</p>
                  <pre className="mt-1 max-h-60 overflow-y-auto rounded-lg bg-muted p-3 font-sans text-sm whitespace-pre-wrap break-words">
                    {preview.preview[0].body}
                  </pre>
                </div>
              </div>
            )}

            {preview.recipients.length > 0 && (
              <div>
                <p className="text-xs text-muted-foreground">
                  Recipients ({preview.recipients.length.toLocaleString()})
                </p>
                <ul className="mt-1 max-h-40 space-y-0.5 overflow-y-auto text-sm">
                  {preview.recipients.slice(0, 20).map((recipient) => (
                    <li key={recipient.lead_id} className="flex justify-between gap-3">
                      <span className="truncate">{recipient.name || 'Unnamed business'}</span>
                      <span className="shrink-0 text-muted-foreground">{recipient.email}</span>
                    </li>
                  ))}
                </ul>
                {preview.recipients.length > 20 && (
                  <p className="mt-1 text-xs text-muted-foreground">
                    +{(preview.recipients.length - 20).toLocaleString()} more in this batch
                  </p>
                )}
              </div>
            )}
          </div>
        )}

        {result && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              <Badge variant="outline" className={RESULT_CLASSES.sent}>
                Sent {result.summary.sent ?? 0}
              </Badge>
              <Badge variant="outline" className={RESULT_CLASSES.failed}>
                Failed {result.summary.failed ?? 0}
              </Badge>
              <Badge variant="outline" className={RESULT_CLASSES.skipped}>
                Skipped {result.summary.skipped ?? 0}
              </Badge>
            </div>
            <Separator />
            <ul className="max-h-72 space-y-1 overflow-y-auto text-sm">
              {result.results.map((entry) => (
                <li
                  key={`${entry.lead_id}-${entry.status}`}
                  className="flex items-start justify-between gap-3 rounded-md border px-2.5 py-1.5"
                >
                  <div className="min-w-0">
                    <p className="truncate">{entry.email}</p>
                    {(entry.error || entry.reason) && (
                      <p className="truncate text-xs text-muted-foreground">
                        {entry.error || entry.reason}
                      </p>
                    )}
                  </div>
                  <Badge variant="outline" className={RESULT_CLASSES[entry.status]}>
                    {entry.status}
                  </Badge>
                </li>
              ))}
            </ul>
          </div>
        )}

        <DialogFooter>
          {preview && !result && mode === 'send' && (
            <Button onClick={() => void handleSend()} disabled={sending || sendable === 0}>
              {sending
                ? 'Sending…'
                : `Send ${sendable.toLocaleString()} email${sendable === 1 ? '' : 's'}`}
            </Button>
          )}
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={sending}>
            {result ? 'Done' : 'Close'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
