import { useMemo, useState } from 'react'
import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  closestCorners,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
} from '@dnd-kit/core'
import { sortableKeyboardCoordinates } from '@dnd-kit/sortable'
import type { Lead, Stage } from '@/lib/types'
import { columnId, computeReorder, groupByStage, type DropTargetId } from '@/lib/kanban'
import type { StagesMap } from '@/lib/api'
import { KanbanColumn } from '@/components/KanbanColumn'
import { LeadCardOverlay } from '@/components/LeadCard'
import { AddStageButton } from '@/components/StageHeaderMenu'

export interface KanbanBoardProps {
  stages: Stage[]
  leads: Lead[]
  visibleLeads: Lead[]
  onEdit: (lead: Lead) => void
  onDelete: (lead: Lead) => void
  onAdd?: (stage: Stage) => void
  onReorder: (stages: StagesMap) => void | Promise<void>
  onEditStage?: (stage: Stage) => void
  onDeleteStage?: (stage: Stage) => void
  onAddStage?: () => void
  dragEnabled?: boolean
}

export function KanbanBoard({
  stages,
  leads,
  visibleLeads,
  onEdit,
  onDelete,
  onAdd,
  onReorder,
  onEditStage,
  onDeleteStage,
  onAddStage,
  dragEnabled = true,
}: KanbanBoardProps) {
  const [activeId, setActiveId] = useState<number | null>(null)
  const [pageByStage, setPageByStage] = useState<Record<number, number>>({})

  const stageIds = useMemo(() => stages.map((stage) => stage.id), [stages])

  function handlePageChange(stage: Stage, page: number) {
    setPageByStage((current) => ({ ...current, [stage.id]: Math.max(0, page) }))
  }

  function handleMoveToStage(lead: Lead, targetStage: Stage) {
    const nextStages = computeReorder(leads, lead.id, columnId(targetStage.id), stageIds)
    if (nextStages) void onReorder(nextStages)
  }

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  )

  const columns = useMemo(
    () => groupByStage(visibleLeads, stageIds),
    [visibleLeads, stageIds],
  )
  const activeLead = activeId != null ? leads.find((lead) => lead.id === activeId) : null

  function handleDragStart(event: DragStartEvent) {
    if (!dragEnabled) return
    const id = event.active.id
    setActiveId(typeof id === 'number' ? id : Number(id))
  }

  function handleDragEnd(event: DragEndEvent) {
    setActiveId(null)
    if (!dragEnabled) return
    const activeLeadId =
      typeof event.active.id === 'number' ? event.active.id : Number(event.active.id)
    if (!Number.isFinite(activeLeadId)) return
    const overId: DropTargetId =
      event.over == null
        ? null
        : typeof event.over.id === 'number'
          ? event.over.id
          : String(event.over.id)
    const nextStages = computeReorder(leads, activeLeadId, overId, stageIds)
    if (nextStages) void onReorder(nextStages)
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={closestCorners}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
      onDragCancel={() => setActiveId(null)}
    >
      <div className="flex items-start gap-3 overflow-x-auto pb-4" style={{ minHeight: '60vh' }}>
        {stages.map((stage) => (
          <KanbanColumn
            key={stage.id}
            stage={stage}
            stages={stages}
            leads={columns[stage.id] ?? []}
            onEdit={onEdit}
            onDelete={onDelete}
            onMove={handleMoveToStage}
            onAdd={onAdd}
            onEditStage={onEditStage}
            onDeleteStage={onDeleteStage}
            dragEnabled={dragEnabled}
            page={pageByStage[stage.id] ?? 0}
            onPageChange={handlePageChange}
          />
        ))}
        {onAddStage && <AddStageButton onClick={onAddStage} />}
      </div>
      <DragOverlay>{activeLead ? <LeadCardOverlay lead={activeLead} /> : null}</DragOverlay>
    </DndContext>
  )
}
