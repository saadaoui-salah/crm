import { useEffect, useState } from 'react'
import type { ScraperRun } from '@/lib/types'
import { api, getErrorMessage } from '@/lib/api'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

export interface ScraperLogDialogProps {
  run: ScraperRun | null
  onClose: () => void
}

/** Shows the (fuller) log tail for a run, fetched from the detail endpoint. */
export function ScraperLogDialog({ run, onClose }: ScraperLogDialogProps) {
  const [detail, setDetail] = useState<ScraperRun | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!run) return
    let cancelled = false
    setDetail(null)
    setError(null)
    setLoading(true)
    api
      .scrapers.getRun(run.id)
      .then((data) => {
        if (!cancelled) setDetail(data)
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
  }, [run])

  const log = (detail ?? run)?.log_tail ?? ''

  return (
    <Dialog
      open={run !== null}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className="sm:max-w-3xl">
        <DialogHeader>
          <DialogTitle>
            Log · {run?.scraper_name} <span className="text-muted-foreground">#{run?.id}</span>
          </DialogTitle>
          <DialogDescription>
            Started {run ? new Date(run.started_at).toLocaleString('en-US') : ''}
          </DialogDescription>
        </DialogHeader>
        <pre className="max-h-[60vh] overflow-auto rounded-lg bg-muted p-3 font-mono text-xs leading-relaxed whitespace-pre-wrap">
          {loading ? 'Loading log…' : error ? error : log.trim() || 'No log output yet.'}
        </pre>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
