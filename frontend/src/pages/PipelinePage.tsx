import { useCallback, useEffect, useMemo, useState } from 'react'
import { toast } from 'sonner'
import { Plus, RefreshCw } from 'lucide-react'
import type { Lead, LeadInput, Stage, StageInput } from '@/lib/types'
import { api, getErrorMessage, type StagesMap } from '@/lib/api'
import {
  applyStagesMap,
  columnId,
  computeReorder,
  EMPTY_FILTERS,
  filterLeads,
  hasActiveFilters,
  sortedStages,
  type FiltersState,
} from '@/lib/kanban'
import { stageColorForIndex } from '@/lib/constants'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { ConfirmDeleteDialog } from '@/components/ConfirmDeleteDialog'
import { Filters } from '@/components/Filters'
import { KanbanBoard } from '@/components/KanbanBoard'
import { LeadFormDialog } from '@/components/LeadFormDialog'
import { StageEditDialog } from '@/components/StageEditDialog'
import { Stats } from '@/components/Stats'

function KanbanSkeleton({ stageCount }: { stageCount: number }) {
  const columns = Math.max(stageCount, 3)
  return (
    <div className="flex gap-3 overflow-hidden">
      {Array.from({ length: columns }).map((_, index) => (
        <div key={index} className="w-72 shrink-0 space-y-2 rounded-xl border bg-muted/40 p-2">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      ))}
    </div>
  )
}

interface StageDialogState {
  open: boolean
  stage: Stage | null
}

export function PipelinePage() {
  const [stages, setStages] = useState<Stage[]>([])
  const [leads, setLeads] = useState<Lead[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filters, setFilters] = useState<FiltersState>(EMPTY_FILTERS)

  const [formOpen, setFormOpen] = useState(false)
  const [formMode, setFormMode] = useState<'create' | 'edit'>('create')
  const [editingLead, setEditingLead] = useState<Lead | null>(null)
  const [initialStage, setInitialStage] = useState<number | undefined>(undefined)
  const [deleteTarget, setDeleteTarget] = useState<Lead | null>(null)
  const [stageDialog, setStageDialog] = useState<StageDialogState>({
    open: false,
    stage: null,
  })

  const stageIds = useMemo(() => stages.map((stage) => stage.id), [stages])

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [stageList, leadList] = await Promise.all([api.stages.list(), api.listLeads()])
      setStages(sortedStages(stageList))
      setLeads(leadList)
      try {
        setCategories(await api.leads.categories())
      } catch {
        setCategories([]) // categories are non-critical
      }
    } catch (err) {
      const message = getErrorMessage(err)
      setError(message)
      toast.error(message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const filteredLeads = useMemo(() => filterLeads(leads, filters), [leads, filters])
  const filtersActive = hasActiveFilters(filters)
  const dragEnabled = !filtersActive && !loading

  function openCreate(stage?: number) {
    setFormMode('create')
    setEditingLead(null)
    setInitialStage(stage ?? stages[0]?.id)
    setFormOpen(true)
  }

  function openEdit(lead: Lead) {
    setFormMode('edit')
    setEditingLead(lead)
    setFormOpen(true)
  }

  async function handleReorder(next: StagesMap) {
    const previous = leads
    setLeads(applyStagesMap(leads, next))
    try {
      await api.reorder(next)
    } catch (err) {
      setLeads(previous)
      toast.error(getErrorMessage(err))
    }
  }

  async function handleLeadSubmit(values: LeadInput) {
    if (formMode === 'edit' && editingLead) {
      const id = editingLead.id
      const stageChanged = editingLead.stage !== values.stage
      const updated = await api.updateLead(id, values)
      const withUpdate = leads.map((lead) => (lead.id === id ? updated : lead))
      const reorderMap = stageChanged
        ? computeReorder(withUpdate, id, columnId(values.stage), stageIds)
        : null
      setLeads(reorderMap ? applyStagesMap(withUpdate, reorderMap) : withUpdate)
      if (reorderMap) {
        try {
          await api.reorder(reorderMap)
        } catch (err) {
          toast.error(getErrorMessage(err))
          void loadData()
        }
      }
      toast.success('Lead updated.')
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

  async function handleStageSubmit(values: StageInput) {
    if (stageDialog.stage) {
      const updated = await api.stages.update(stageDialog.stage.id, values)
      setStages((prev) => sortedStages(prev.map((stage) => (stage.id === updated.id ? updated : stage))))
      toast.success('Stage updated.')
    } else {
      const created = await api.stages.create({
        ...values,
        color: values.color ?? stageColorForIndex(stages.length),
      })
      setStages((prev) => sortedStages([...prev, created]))
      toast.success(`Stage "${created.name}" created.`)
    }
  }

  async function handleDeleteStage(stage: Stage) {
    try {
      await api.stages.remove(stage.id)
      setStages((prev) => prev.filter((item) => item.id !== stage.id))
      toast.success(`Stage "${stage.name}" deleted.`)
    } catch (err) {
      // Surfaces the backend 400 {"detail": "Stage has N leads"} message.
      toast.error(getErrorMessage(err))
    }
  }

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Pipeline</h1>
          <p className="text-sm text-muted-foreground">
            Drag leads between stages, or use each card&apos;s move menu.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => void loadData()} disabled={loading}>
            <RefreshCw className={loading ? 'animate-spin' : undefined} />
            <span className="hidden sm:inline">Refresh</span>
          </Button>
          <Button size="sm" onClick={() => openCreate()} disabled={stages.length === 0}>
            <Plus />
            Add New Lead
          </Button>
        </div>
      </div>

      <Stats leads={filteredLeads} />

      <Filters
        filters={filters}
        onChange={setFilters}
        shownCount={filteredLeads.length}
        totalCount={leads.length}
        stages={stages}
        categories={categories}
      />

      {filtersActive && !loading && !error && (
        <p className="text-xs text-muted-foreground">
          Drag &amp; drop reordering is disabled while filters are active. Clear filters to
          reorder leads.
        </p>
      )}

      {loading ? (
        <KanbanSkeleton stageCount={stages.length} />
      ) : error ? (
        <div className="rounded-xl border border-destructive/30 bg-destructive/10 p-8 text-center">
          <p className="text-sm font-medium text-destructive">Couldn't load the pipeline</p>
          <p className="mt-1 text-sm text-muted-foreground">{error}</p>
          <Button variant="outline" size="sm" className="mt-4" onClick={() => void loadData()}>
            Retry
          </Button>
        </div>
      ) : (
        <KanbanBoard
          stages={stages}
          leads={leads}
          visibleLeads={filteredLeads}
          onEdit={openEdit}
          onDelete={setDeleteTarget}
          onAdd={(stage) => openCreate(stage.id)}
          onReorder={handleReorder}
          onEditStage={(stage) => setStageDialog({ open: true, stage })}
          onDeleteStage={(stage) => void handleDeleteStage(stage)}
          onAddStage={() => setStageDialog({ open: true, stage: null })}
          dragEnabled={dragEnabled}
        />
      )}

      <LeadFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        mode={formMode}
        lead={editingLead}
        stages={stages}
        initialStage={initialStage}
        onSubmit={handleLeadSubmit}
      />

      <StageEditDialog
        open={stageDialog.open}
        onOpenChange={(open) => setStageDialog((prev) => ({ ...prev, open }))}
        stage={stageDialog.stage}
        defaultColor={stageColorForIndex(stages.length)}
        onSubmit={handleStageSubmit}
      />

      <ConfirmDeleteDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
        title="Delete lead"
        description={
          deleteTarget
            ? `Permanently delete "${deleteTarget.business_name || deleteTarget.contact_name}"? This cannot be undone.`
            : ''
        }
        onConfirm={async () => {
          if (deleteTarget) await handleDelete(deleteTarget)
        }}
      />
    </>
  )
}
