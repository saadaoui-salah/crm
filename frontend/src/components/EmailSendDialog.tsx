import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import type { SendJob } from '@/lib/types'
import {
  api,
  getErrorMessage,
  type BulkEmailDryRun,
  type BulkEmailSendResponse,
} from '@/lib/api'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'

export type EmailScope = { selection: 'selected' | 'all'; lead_ids?: number[] }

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
  const [delay, setDelay] = useState(5)
  const [job, setJob] = useState<SendJob | null>(null)
  const finishedRef = useRef(false)
  const onOpenChangeRef = useRef(onOpenChange)
  useEffect(() => {
    onOpenChangeRef.current = onOpenChange
  }, [onOpenChange])

  // Fresh state every time the dialog opens.
  useEffect(() => {
    if (!open) return
    setDelay(5)
    setJob(null)
    finishedRef.current = false
  }, [open])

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
        delay_seconds: delay,
      })
      if (!data.dry_run) {
        setResult(data)
        toast.success(
          `Sending started for ${data.total.toLocaleString()} email${data.total === 1 ? '' : 's'}.`,
        )
        await onCompleted()
      }
    } catch (err) {
      setError(getErrorMessage(err))
      toast.error(getErrorMessage(err))
    } finally {
      setSending(false)
    }
  }

  // Poll the send job every 1.5s while the dialog is open; the interval is
  // cleared when the dialog closes, the job reaches a terminal state, or the
  // component unmounts.
  const jobId = result?.job_id ?? null
  useEffect(() => {
    if (!open || jobId == null) return
    let cancelled = false

    async function tick() {
      if (finishedRef.current) return
      try {
        const next = await api.sendJob.get(jobId as number | string)
        if (cancelled || finishedRef.current) return
        setJob(next)
        if (next.state === 'done') {
          finishedRef.current = true
          const failedNote = next.failed > 0 ? `, ${next.failed} failed` : ''
          toast.success(
            `Sent ${next.sent.toLocaleString()} email${next.sent === 1 ? '' : 's'}${failedNote}.`,
          )
          onOpenChangeRef.current(false)
        } else if (next.state === 'failed') {
          finishedRef.current = true
          toast.error(next.errors[0] ?? 'The send job failed.')
        }
      } catch {
        // Transient poll failure — the next tick will retry.
      }
    }

    void tick()
    const timer = window.setInterval(() => {
      void tick()
    }, 1500)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [open, jobId])

  const title = result
    ? job?.state === 'done'
      ? 'Batch complete'
      : job?.state === 'failed'
        ? 'Batch failed'
        : 'Sending batch'
    : mode === 'send'
      ? 'Send email batch'
      : 'Preview email batch'
  const sendable = preview?.summary.batch ?? 0
  const progressTotal = result?.total ?? 0
  const progressDone = (job?.sent ?? 0) + (job?.failed ?? 0)
  const progress =
    progressTotal > 0 ? Math.min(100, Math.round((progressDone / progressTotal) * 100)) : 0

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
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-medium">
                  {job?.state === 'done'
                    ? 'Send complete'
                    : job?.state === 'failed'
                      ? 'Send failed'
                      : 'Sending…'}
                </p>
                <p className="text-sm tabular-nums text-muted-foreground">
                  {(job?.sent ?? 0).toLocaleString()} / {result.total.toLocaleString()} sent
                </p>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-muted">
                <div
                  className="h-full rounded-full bg-primary transition-all duration-500"
                  style={{ width: `${progress}%` }}
                  role="progressbar"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={progress}
                />
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
                <span>Sent: {(job?.sent ?? 0).toLocaleString()}</span>
                <span>Failed: {(job?.failed ?? 0).toLocaleString()}</span>
                <span>Total: {result.total.toLocaleString()}</span>
                {job?.state === 'running' && <span>Job #{String(result.job_id)}</span>}
              </div>
            </div>

            {(job?.errors.length ?? 0) > 0 && (
              <div className="max-h-40 overflow-y-auto rounded-lg border border-destructive/30 bg-destructive/10 p-3">
                <p className="text-xs font-medium text-destructive">
                  Errors ({job?.errors.length})
                </p>
                <ul className="mt-1 space-y-0.5 text-xs text-muted-foreground">
                  {job?.errors.slice(0, 20).map((message, index) => (
                    <li key={index} className="whitespace-pre-wrap break-words">
                      {message}
                    </li>
                  ))}
                  {(job?.errors.length ?? 0) > 20 && (
                    <li>+{(job?.errors.length ?? 0) - 20} more</li>
                  )}
                </ul>
              </div>
            )}
            <Separator />
            <p className="text-xs text-muted-foreground">
              Sending continues in the background. You can close this dialog and revisit the
              Emails page later.
            </p>
          </div>
        )}

        {preview && !result && mode === 'send' && (
          <div className="rounded-lg border bg-muted/30 p-3">
            <Label htmlFor="delay-seconds" className="text-sm">
              Delay between emails (seconds)
            </Label>
            <Input
              id="delay-seconds"
              type="number"
              min={0}
              max={3600}
              value={delay}
              className="mt-1.5 w-32"
              onChange={(event) => {
                const value = Number(event.target.value)
                setDelay(Number.isFinite(value) ? Math.min(3600, Math.max(0, value)) : 0)
              }}
            />
            <p className="mt-1.5 text-xs text-muted-foreground">
              0 sends as fast as Gmail allows
            </p>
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
