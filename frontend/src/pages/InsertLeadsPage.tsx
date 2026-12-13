import { useCallback, useEffect, useRef, useState, type ChangeEvent } from 'react'
import { toast } from 'sonner'
import { Download, ListPlus, Upload } from 'lucide-react'
import type { Lead, Stage } from '@/lib/types'
import { api, getErrorMessage, type LeadPoolParams } from '@/lib/api'
import { EMPTY_POOL_FILTERS, type PoolFilters } from '@/lib/leadPool'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { LeadPoolFilters } from '@/components/leads/LeadPoolFilters'
import { LeadPoolTable } from '@/components/leads/LeadPoolTable'

const PAGE_SIZE = 50

interface PoolPage {
  count: number
  results: Lead[]
}

/**
 * Insert Leads page — browse the scraped lead pool with server-side filters
 * and bulk-move selected leads into a pipeline stage.
 */
export function InsertLeadsPage() {
  const [filters, setFilters] = useState<PoolFilters>(EMPTY_POOL_FILTERS)
  const [page, setPage] = useState(0)
  const [data, setData] = useState<PoolPage>({ count: 0, results: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  const [categories, setCategories] = useState<string[]>([])
  const [stages, setStages] = useState<Stage[]>([])
  const [selected, setSelected] = useState<Set<number>>(new Set())
  const [targetStage, setTargetStage] = useState<number | null>(null)
  const [moving, setMoving] = useState(false)
  const [importing, setImporting] = useState(false)
  const [importProcessed, setImportProcessed] = useState(0)
  const [exporting, setExporting] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const loadMeta = useCallback(async () => {
    try {
      const [stageList, categoryList] = await Promise.all([
        api.stages.list(),
        api.leads.categories(),
      ])
      setStages(stageList)
      setCategories(categoryList)
      setTargetStage((current) => current ?? stageList[0]?.id ?? null)
    } catch (err) {
      toast.error(getErrorMessage(err))
    }
  }, [])

  useEffect(() => {
    void loadMeta()
  }, [loadMeta])

  const buildParams = useCallback(
    (pageNumber: number): LeadPoolParams => {
      const params: LeadPoolParams = { page: pageNumber + 1, page_size: PAGE_SIZE }
      if (filters.category !== 'all') params.category = filters.category
      if (filters.has_email) params.has_email = true
      if (filters.has_website) params.has_website = true
      if (filters.has_phone) params.has_phone = true
      const search = filters.search.trim()
      if (search) params.search = search
      return params
    },
    [filters],
  )

  const loadPool = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await api.leads.pool(buildParams(page)))
    } catch (err) {
      const message = getErrorMessage(err)
      setError(message)
      toast.error(message)
    } finally {
      setLoading(false)
    }
  }, [buildParams, page])

  // Fetch on filter/page change; debounce keystrokes in the search box.
  useEffect(() => {
    const delay = filters.search.trim() ? 350 : 0
    const timer = window.setTimeout(() => {
      void loadPool()
    }, delay)
    return () => window.clearTimeout(timer)
  }, [loadPool, reloadKey, filters.search])

  const pageCount = Math.ceil(data.count / PAGE_SIZE)

  function updateFilters(next: PoolFilters) {
    setFilters(next)
    setPage(0)
    setSelected(new Set())
  }

  function resetFilters() {
    setFilters(EMPTY_POOL_FILTERS)
    setPage(0)
    setSelected(new Set())
  }

  function toggleSelected(id: number) {
    setSelected((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  function togglePage(checked: boolean) {
    setSelected((current) => {
      const next = new Set(current)
      for (const lead of data.results) {
        if (checked) next.add(lead.id)
        else next.delete(lead.id)
      }
      return next
    })
  }

  async function handleAddToPipeline() {
    if (!targetStage) {
      toast.error('Choose a target stage first.')
      return
    }
    const stage = stages.find((item) => item.id === targetStage)
    setMoving(true)
    try {
      const { updated } = await api.leads.bulkMove([...selected], targetStage)
      toast.success(
        `${updated} lead${updated === 1 ? '' : 's'} added to ${stage ? `“${stage.name}”` : 'the stage'}.`,
      )
      setSelected(new Set())
      setReloadKey((value) => value + 1)
      void loadMeta() // refresh stage lead counts
    } catch (err) {
      toast.error(getErrorMessage(err))
    } finally {
      setMoving(false)
    }
  }

  async function handleImportFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setImporting(true)
    try {
      const { job_id } = await api.leads.importCsv(file)
      let job = await api.leads.getImportJob(job_id)
      for (let attempt = 0; job.state === 'running' && attempt < 240; attempt++) {
        setImportProcessed(job.processed)
        await new Promise((resolve) => setTimeout(resolve, 1500))
        job = await api.leads.getImportJob(job_id)
      }
      setImportProcessed(job.processed)
      const summary =
        job.state === 'failed'
          ? 'Import failed.'
          : `${job.created} lead${job.created === 1 ? '' : 's'} imported${
              job.skipped ? `, ${job.skipped} skipped` : ''
            }.`
      if (job.state === 'failed' || job.errors.length > 0) {
        toast.warning(summary, { description: job.errors.slice(0, 3).join('\n') })
      } else {
        toast.success(summary)
      }
      setReloadKey((value) => value + 1)
      void loadMeta()
    } catch (err) {
      toast.error(getErrorMessage(err))
    } finally {
      setImporting(false)
      setImportProcessed(0)
    }
  }

  async function handleExport() {
    setExporting(true)
    try {
      const { page: _page, page_size: _pageSize, ...activeFilters } = buildParams(0)
      await api.leads.exportCsv(activeFilters)
      toast.success('Leads exported.')
    } catch (err) {
      toast.error(getErrorMessage(err))
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Insert Leads</h1>
          <p className="text-sm text-muted-foreground">
            Browse the scraped lead pool and move leads into pipeline stages.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={(event) => void handleImportFile(event)}
          />
          <Button
            variant="outline"
            size="sm"
            disabled={importing}
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload />
            {importing
              ? `Importing…${importProcessed ? ` ${importProcessed} rows` : ''}`
              : 'Import CSV'}
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={exporting}
            onClick={() => void handleExport()}
          >
            <Download />
            {exporting ? 'Exporting…' : 'Export CSV'}
          </Button>
        </div>
      </div>

      <LeadPoolFilters
        filters={filters}
        categories={categories}
        onChange={updateFilters}
        onReset={resetFilters}
      />

      {error && data.results.length === 0 && !loading ? (
        <div className="rounded-xl border border-destructive/30 bg-destructive/10 p-8 text-center">
          <p className="text-sm font-medium text-destructive">Couldn&apos;t load the lead pool</p>
          <p className="mt-1 text-sm text-muted-foreground">{error}</p>
          <Button variant="outline" size="sm" className="mt-4" onClick={() => void loadPool()}>
            Retry
          </Button>
        </div>
      ) : (
        <>
          <LeadPoolTable
            leads={data.results}
            loading={loading}
            selectedIds={selected}
            onToggle={toggleSelected}
            onTogglePage={togglePage}
            page={page}
            pageCount={pageCount}
            total={data.count}
            onPageChange={setPage}
          />

          {selected.size > 0 && (
            <div className="sticky bottom-4 z-20 flex flex-wrap items-center gap-3 rounded-xl border bg-card p-3 shadow-lg">
              <p className="text-sm font-medium">
                {selected.size.toLocaleString()} selected
              </p>
              <Select
                value={targetStage != null ? String(targetStage) : undefined}
                onValueChange={(value) => setTargetStage(Number(value))}
              >
                <SelectTrigger className="w-52" aria-label="Target stage">
                  <SelectValue placeholder="Target stage" />
                </SelectTrigger>
                <SelectContent>
                  {stages.map((stage) => (
                    <SelectItem key={stage.id} value={String(stage.id)}>
                      {stage.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button size="sm" disabled={moving || targetStage == null} onClick={() => void handleAddToPipeline()}>
                <ListPlus />
                {moving ? 'Adding…' : 'Add to pipeline'}
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setSelected(new Set())}>
                Clear selection
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
