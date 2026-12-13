import { useEffect, useMemo, useState } from 'react'
import { Table2, Terminal } from 'lucide-react'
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

type ItemRow = Record<string, unknown>

function formatCell(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  return String(value)
}

/** Union of every item's keys, most common first, ties by first appearance. */
function columnsFor(items: ItemRow[]): string[] {
  const counts = new Map<string, number>()
  const firstSeen = new Map<string, number>()
  items.forEach((item, index) => {
    for (const key of Object.keys(item)) {
      counts.set(key, (counts.get(key) ?? 0) + 1)
      if (!firstSeen.has(key)) firstSeen.set(key, index)
    }
  })
  return [...counts.keys()].sort(
    (a, b) =>
      (counts.get(b) ?? 0) - (counts.get(a) ?? 0) ||
      (firstSeen.get(a) ?? 0) - (firstSeen.get(b) ?? 0),
  )
}

/**
 * Shows a run's log: scraped items as an auto-columned table (any scraper
 * whose output is dict/JSON lines) with the raw log one toggle away.
 */
export function ScraperLogDialog({ run, onClose }: ScraperLogDialogProps) {
  const [detail, setDetail] = useState<ScraperRun | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [view, setView] = useState<'table' | 'raw'>('table')

  useEffect(() => {
    if (!run) return
    let cancelled = false
    setDetail(null)
    setError(null)
    setView('table')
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
  const items = useMemo(() => (detail?.items ?? []) as ItemRow[], [detail])
  const columns = useMemo(() => columnsFor(items), [items])
  const effectiveView = view === 'table' && items.length === 0 ? 'raw' : view

  return (
    <Dialog
      open={run !== null}
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
    >
      <DialogContent className="sm:max-w-5xl">
        <DialogHeader>
          <DialogTitle>
            Log · {run?.scraper_name} <span className="text-muted-foreground">#{run?.id}</span>
          </DialogTitle>
          <DialogDescription>
            Started {run ? new Date(run.started_at).toLocaleString('en-US') : ''}
          </DialogDescription>
        </DialogHeader>

        <div className="flex items-center gap-1">
          <Button
            size="sm"
            variant={effectiveView === 'table' ? 'secondary' : 'ghost'}
            onClick={() => setView('table')}
            disabled={items.length === 0}
          >
            <Table2 />
            Table{items.length > 0 ? ` (${items.length})` : ''}
          </Button>
          <Button
            size="sm"
            variant={effectiveView === 'raw' ? 'secondary' : 'ghost'}
            onClick={() => setView('raw')}
          >
            <Terminal />
            Raw log
          </Button>
        </div>

        {effectiveView === 'table' ? (
          <div className="max-h-[60vh] overflow-auto rounded-lg border">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-muted text-left">
                <tr>
                  {columns.map((column) => (
                    <th
                      key={column}
                      className="px-3 py-2 font-medium whitespace-nowrap text-muted-foreground"
                    >
                      {column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.map((item, index) => (
                  <tr key={index} className="border-t align-top hover:bg-muted/40">
                    {columns.map((column) => {
                      const text = formatCell(item[column])
                      return (
                        <td
                          key={column}
                          className="max-w-64 truncate px-3 py-1.5 font-mono"
                          title={text}
                        >
                          {text}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <pre className="max-h-[60vh] overflow-auto rounded-lg bg-muted p-3 font-mono text-xs leading-relaxed whitespace-pre-wrap">
            {loading ? 'Loading log…' : error ? error : log.trim() || 'No log output yet.'}
          </pre>
        )}

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
