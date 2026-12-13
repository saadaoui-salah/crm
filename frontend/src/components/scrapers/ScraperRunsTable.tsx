import { formatDateTime } from '@/lib/format'
import type { ScraperRun, ScraperRunStatus } from '@/lib/types'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

const STATUS_META: Record<ScraperRunStatus, { label: string; className: string }> = {
  running: {
    label: 'Running',
    className:
      'border-sky-200 bg-sky-100 text-sky-700 dark:border-sky-900 dark:bg-sky-950 dark:text-sky-300',
  },
  finished: {
    label: 'Finished',
    className:
      'border-emerald-200 bg-emerald-100 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300',
  },
  failed: {
    label: 'Failed',
    className:
      'border-red-200 bg-red-100 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300',
  },
  stopped: {
    label: 'Stopped',
    className:
      'border-amber-200 bg-amber-100 text-amber-700 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-300',
  },
}

function StatusBadge({ status }: { status: ScraperRunStatus }) {
  const meta = STATUS_META[status] ?? { label: status, className: '' }
  return (
    <Badge variant="outline" className={meta.className}>
      {status === 'running' && (
        <span className="size-1.5 shrink-0 animate-pulse rounded-full bg-current" aria-hidden />
      )}
      {meta.label}
    </Badge>
  )
}

export interface ScraperRunsTableProps {
  runs: ScraperRun[]
  loading: boolean
  onStop: (run: ScraperRun) => void
  onViewLog: (run: ScraperRun) => void
}

export function ScraperRunsTable({ runs, loading, onStop, onViewLog }: ScraperRunsTableProps) {
  if (loading && runs.length === 0) {
    return (
      <div className="space-y-2 rounded-xl border bg-card p-3">
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-8 w-full" />
      </div>
    )
  }

  if (runs.length === 0) {
    return (
      <div className="rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
        No runs yet. Launch a scraper above and its runs will appear here.
      </div>
    )
  }

  return (
    <div className="overflow-x-auto rounded-xl border bg-card">
      <table className="w-full min-w-[820px] text-sm">
        <thead className="border-b bg-muted/40 text-left text-xs text-muted-foreground">
          <tr>
            <th className="px-3 py-2.5 font-medium">Scraper</th>
            <th className="px-3 py-2.5 font-medium">Status</th>
            <th className="px-3 py-2.5 font-medium">Started</th>
            <th className="px-3 py-2.5 font-medium">Finished</th>
            <th className="px-3 py-2.5 font-medium">Exit code</th>
            <th className="px-3 py-2.5 text-right font-medium">Actions</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.id} className="border-b last:border-0 hover:bg-muted/30">
              <td className="max-w-56 px-3 py-2.5 align-top">
                <p className="truncate font-medium">{run.scraper_name}</p>
                <p className="truncate text-xs text-muted-foreground">Run #{run.id}</p>
              </td>
              <td className="px-3 py-2.5 align-top">
                <StatusBadge status={run.status} />
              </td>
              <td className="px-3 py-2.5 align-top text-xs text-muted-foreground">
                {formatDateTime(run.started_at)}
              </td>
              <td className="px-3 py-2.5 align-top text-xs text-muted-foreground">
                {formatDateTime(run.finished_at)}
              </td>
              <td className="px-3 py-2.5 align-top text-xs tabular-nums text-muted-foreground">
                {run.exit_code ?? '—'}
              </td>
              <td className="px-3 py-2.5 align-top">
                <div className="flex justify-end gap-1.5">
                  {run.status === 'running' && (
                    <Button variant="outline" size="sm" onClick={() => onStop(run)}>
                      Stop
                    </Button>
                  )}
                  <Button variant="outline" size="sm" onClick={() => onViewLog(run)}>
                    View log
                  </Button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
