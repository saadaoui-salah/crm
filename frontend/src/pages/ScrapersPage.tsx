import { useCallback, useEffect, useState } from 'react'
import { toast } from 'sonner'
import { Bot, RefreshCw } from 'lucide-react'
import type { ScraperDefinition, ScraperRun } from '@/lib/types'
import { api, getErrorMessage } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { ScraperCard } from '@/components/scrapers/ScraperCard'
import { ScraperLogDialog } from '@/components/scrapers/ScraperLogDialog'
import { ScraperRunsTable } from '@/components/scrapers/ScraperRunsTable'

/**
 * Scrapers page — scraper definitions with per-argument run forms plus a
 * run history that auto-polls every 2s while any run is still running.
 */
export function ScrapersPage() {
  const [definitions, setDefinitions] = useState<ScraperDefinition[]>([])
  const [runs, setRuns] = useState<ScraperRun[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [launchingId, setLaunchingId] = useState<number | null>(null)
  const [logRun, setLogRun] = useState<ScraperRun | null>(null)

  /** Silent refresh used by polling and post-action reloads. */
  const refreshRuns = useCallback(async () => {
    try {
      setRuns(await api.scrapers.listRuns())
    } catch {
      // Keep the last known runs; polling will retry on the next tick.
    }
  }, [])

  const loadPage = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [scraperList, runList] = await Promise.all([api.scrapers.list(), api.scrapers.listRuns()])
      setDefinitions(scraperList.scrapers)
      setRuns(runList)
    } catch (err) {
      const message = getErrorMessage(err)
      setError(message)
      toast.error(message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadPage()
  }, [loadPage])

  // Auto-poll runs every 2s while at least one run is active; cleared on
  // unmount or once no run is 'running' anymore.
  const hasRunning = runs.some((run) => run.status === 'running')
  useEffect(() => {
    if (!hasRunning) return
    const timer = window.setInterval(() => {
      void refreshRuns()
    }, 2000)
    return () => window.clearInterval(timer)
  }, [hasRunning, refreshRuns])

  async function handleRun(id: number, args: Record<string, unknown>) {
    setLaunchingId(id)
    try {
      const { run_id } = await api.scrapers.run(id, args)
      toast.success(`Run #${run_id} started.`)
      await refreshRuns()
    } catch (err) {
      // Includes the 409 "already running" case surfaced by the backend.
      toast.error(getErrorMessage(err))
    } finally {
      setLaunchingId(null)
    }
  }

  async function handleStop(run: ScraperRun) {
    try {
      await api.scrapers.stopRun(run.id)
      toast.success(`Stopping run #${run.id}.`)
      await refreshRuns()
    } catch (err) {
      toast.error(getErrorMessage(err))
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Scrapers</h1>
          <p className="text-sm text-muted-foreground">
            Configure and run lead scrapers; monitor run logs.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => void loadPage()} disabled={loading}>
          <RefreshCw className={loading ? 'animate-spin' : undefined} />
          <span className="hidden sm:inline">Refresh</span>
        </Button>
      </div>

      {loading && definitions.length === 0 ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-44 w-full" />
          ))}
        </div>
      ) : error ? (
        <div className="rounded-xl border border-destructive/30 bg-destructive/10 p-8 text-center">
          <p className="text-sm font-medium text-destructive">Couldn&apos;t load scrapers</p>
          <p className="mt-1 text-sm text-muted-foreground">{error}</p>
          <Button variant="outline" size="sm" className="mt-4" onClick={() => void loadPage()}>
            Retry
          </Button>
        </div>
      ) : definitions.length === 0 ? (
        <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed p-12 text-center">
          <Bot className="size-8 text-muted-foreground" />
          <p className="text-sm font-medium">No scrapers registered</p>
          <p className="max-w-md text-sm text-muted-foreground">
            Scraper definitions will appear here once the backend registers them.
          </p>
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {definitions.map((definition) => (
            <ScraperCard
              key={definition.id}
              definition={definition}
              launching={launchingId === definition.id}
              onRun={handleRun}
            />
          ))}
        </div>
      )}

      <div className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-base font-semibold">Runs</h2>
          <p className="text-xs text-muted-foreground" aria-live="polite">
            {hasRunning ? 'Refreshing every 2s while a run is active' : `${runs.length} run${runs.length === 1 ? '' : 's'}`}
          </p>
        </div>
        <ScraperRunsTable
          runs={runs}
          loading={loading}
          onStop={(run) => void handleStop(run)}
          onViewLog={setLogRun}
        />
      </div>

      <ScraperLogDialog run={logRun} onClose={() => setLogRun(null)} />
    </div>
  )
}
