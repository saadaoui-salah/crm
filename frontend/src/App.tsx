import { useCallback, useEffect, useMemo, useState } from 'react'
import { toast } from 'sonner'
import { Kanban, Mail, Plus, RefreshCw } from 'lucide-react'
import type { Lead, LeadInput, Stage } from '@/lib/types'
import { STAGES } from '@/lib/types'
import { api, getErrorMessage, type StagesMap } from '@/lib/api'
import {
  applyStagesMap,
  computeReorder,
  EMPTY_FILTERS,
  filterLeads,
  hasActiveFilters,
  type FiltersState,
} from '@/lib/kanban'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { Toaster } from '@/components/ui/sonner'
import { ConfirmDeleteDialog } from '@/components/ConfirmDeleteDialog'
import { EmailCampaigns } from '@/components/EmailCampaigns'
import { EmailTemplates } from '@/components/EmailTemplates'
import { Filters } from '@/components/Filters'
import { KanbanBoard } from '@/components/KanbanBoard'
import { LeadFormDialog } from '@/components/LeadFormDialog'
import { Stats } from '@/components/Stats'

function KanbanSkeleton() {
  return (
    <div className="flex gap-3 overflow-hidden">
      {STAGES.map((stage) => (
        <div key={stage} className="w-72 shrink-0 space-y-2 rounded-xl border bg-muted/40 p-2">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      ))}
    </div>
  )
}

export default function App() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [view, setView] = useState<'pipeline' | 'emails'>('pipeline')
  const [filters, setFilters] = useState<FiltersState>(EMPTY_FILTERS)

  const [formOpen, setFormOpen] = useState(false)
  const [formMode, setFormMode] = useState<'create' | 'edit'>('create')
  const [editingLead, setEditingLead] = useState<Lead | null>(null)
  const [initialStage, setInitialStage] = useState<Stage>('new')
  const [deleteTarget, setDeleteTarget] = useState<Lead | null>(null)

  const refetchLeads = useCallback(async (): Promise<Lead[]> => {
    const data = await api.listLeads()
    setLeads(data)
    return data
  }, [])

  const loadLeads = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      await refetchLeads()
    } catch (err) {
      const message = getErrorMessage(err)
      setError(message)
      toast.error(message)
    } finally {
      setLoading(false)
    }
  }, [refetchLeads])

  useEffect(() => {
    void loadLeads()
  }, [loadLeads])

  const filteredLeads = useMemo(() => filterLeads(leads, filters), [leads, filters])
  const filtersActive = hasActiveFilters(filters)
  const dragEnabled = !filtersActive && !loading

  function openCreate(stage: Stage = 'new') {
    setFormMode('create')
    setEditingLead(null)
    setInitialStage(stage)
    setFormOpen(true)
  }

  function openEdit(lead: Lead) {
    setFormMode('edit')
    setEditingLead(lead)
    setFormOpen(true)
  }

  async function handleReorder(stages: StagesMap) {
    const previous = leads
    setLeads(applyStagesMap(leads, stages))
    try {
      const updated = await api.reorder(stages)
      setLeads(updated)
    } catch (err) {
      setLeads(previous)
      toast.error(getErrorMessage(err))
    }
  }

  async function handleLeadSubmit(values: LeadInput) {
    if (formMode === 'edit' && editingLead) {
      const id = editingLead.id
      const originalStage = editingLead.stage
      const stageChanged = originalStage !== values.stage
      try {
        const updated = await api.updateLead(id, values)
        if (stageChanged) {
          const stages = computeReorder(leads, id, `stage:${values.stage}`)
          if (stages) {
            const reordered = await api.reorder(stages)
            setLeads(reordered)
          } else {
            setLeads((prev) => prev.map((lead) => (lead.id === id ? updated : lead)))
          }
        } else {
          setLeads((prev) => prev.map((lead) => (lead.id === id ? updated : lead)))
        }
        toast.success('Lead updated.')
      } catch (err) {
        try {
          await refetchLeads()
        } catch {
          /* keep original error */
        }
        throw err
      }
    } else {
      const created = await api.createLead(values)
      setLeads((prev) => [...prev, created])
      toast.success('Lead created.')
    }
  }

  async function handleDelete(lead: Lead) {
    await api.deleteLead(lead.id)
    setLeads((prev) => prev.filter((item) => item.id !== lead.id))
    toast.success('Lead deleted.')
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1800px] flex-wrap items-center justify-between gap-3 px-4 py-3 md:px-6">
          <div className="flex items-center gap-2.5">
            <div className="rounded-lg bg-primary p-2 text-primary-foreground">
              <Kanban className="size-5" />
            </div>
            <div>
              <h1 className="text-lg leading-tight font-semibold">WebDev CRM</h1>
              <p className="text-xs text-muted-foreground">Leads pipeline for web development projects</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-0.5 rounded-lg border p-0.5">
              <Button
                variant={view === 'pipeline' ? 'secondary' : 'ghost'}
                size="sm"
                onClick={() => setView('pipeline')}
                aria-pressed={view === 'pipeline'}
              >
                <Kanban />
                <span className="hidden md:inline">Pipeline</span>
              </Button>
              <Button
                variant={view === 'emails' ? 'secondary' : 'ghost'}
                size="sm"
                onClick={() => setView('emails')}
                aria-pressed={view === 'emails'}
              >
                <Mail />
                <span className="hidden md:inline">Email Campaigns</span>
              </Button>
            </div>
            <EmailTemplates />
            <Button
              variant="outline"
              size="sm"
              onClick={() => void loadLeads()}
              disabled={loading}
            >
              <RefreshCw className={loading ? 'animate-spin' : undefined} />
              <span className="hidden sm:inline">Refresh</span>
            </Button>
            {view === 'pipeline' && (
              <Button size="sm" onClick={() => openCreate()}>
                <Plus />
                Add New Lead
              </Button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1800px] space-y-5 px-4 py-5 md:px-6">
        {view === 'pipeline' ? (
          <>
            <Stats leads={filteredLeads} />

            <Filters
              filters={filters}
              onChange={setFilters}
              shownCount={filteredLeads.length}
              totalCount={leads.length}
            />

            {filtersActive && !loading && !error && (
              <p className="text-xs text-muted-foreground">
                Drag &amp; drop reordering is disabled while filters are active. Clear filters to
                reorder leads.
              </p>
            )}

            {loading ? (
              <KanbanSkeleton />
            ) : error ? (
              <div className="rounded-xl border border-destructive/30 bg-destructive/10 p-8 text-center">
                <p className="text-sm font-medium text-destructive">Couldn't load leads</p>
                <p className="mt-1 text-sm text-muted-foreground">{error}</p>
                <Button
                  variant="outline"
                  size="sm"
                  className="mt-4"
                  onClick={() => void loadLeads()}
                >
                  Retry
                </Button>
              </div>
            ) : (
              <KanbanBoard
                leads={leads}
                visibleLeads={filteredLeads}
                onEdit={openEdit}
                onDelete={setDeleteTarget}
                onAdd={openCreate}
                onReorder={handleReorder}
                dragEnabled={dragEnabled}
              />
            )}
          </>
        ) : (
          <EmailCampaigns leads={leads} loading={loading} error={error} onRefresh={loadLeads} />
        )}
      </main>

      <LeadFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        mode={formMode}
        lead={editingLead}
        initialStage={initialStage}
        onSubmit={handleLeadSubmit}
      />

      <ConfirmDeleteDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
        title="Delete lead"
        description={
          deleteTarget
            ? `Permanently delete "${deleteTarget.project_title || deleteTarget.contact_name}"? This cannot be undone.`
            : ''
        }
        onConfirm={async () => {
          if (deleteTarget) await handleDelete(deleteTarget)
        }}
      />

      <Toaster richColors position="top-right" />
    </div>
  )
}
