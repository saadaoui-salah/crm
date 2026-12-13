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
import { STAGES } from '@/lib/types'
import { columnId, computeReorder, groupByStage, type DropTargetId } from '@/lib/kanban'
import type { StagesMap } from '@/lib/api'
import { KanbanColumn } from '@/components/KanbanColumn'
import { LeadCardOverlay } from '@/components/LeadCard'

export interface KanbanBoardProps {
  leads: Lead[]
  visibleLeads: Lead[]
  onEdit: (lead: Lead) => void
  onDelete: (lead: Lead) => void
  onAdd?: (stage: Stage) => void
  onReorder: (stages: StagesMap) => void | Promise<void>
  dragEnabled?: boolean
}

function emptyPageMap(): Record<Stage, number> {
  const pages = {} as Record<Stage, number>
  for (const stage of STAGES) pages[stage] = 0
  return pages
}

export function KanbanBoard({
  leads,
  visibleLeads,
  onEdit,
  onDelete,
  onAdd,
  onReorder,
  dragEnabled = true,
}: KanbanBoardProps) {
  const [activeId, setActiveId] = useState<number | null>(null)
  const [pageByStage, setPageByStage] = useState<Record<Stage, number>>(emptyPageMap)

  function handlePageChange(stage: Stage, page: number) {
    setPageByStage((current) => ({ ...current, [stage]: Math.max(0, page) }))
  }

  function handleMoveToStage(lead: Lead, targetStage: Stage) {
    const nextStages = computeReorder(leads, lead.id, columnId(targetStage))
    if (nextStages) void onReorder(nextStages)
  }

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  )

  const columns = useMemo(() => groupByStage(visibleLeads), [visibleLeads])
  const activeLead = activeId != null ? leads.find((lead) => lead.id === activeId) : null

  function handleDragStart(event: DragStartEvent) {
    if (!dragEnabled) return
    const id = event.active.id
    setActiveId(typeof id === 'number' ? id : Number(id))
  }

  function handleDragEnd(event: DragEndEvent) {
    setActiveId(null)
    if (!dragEnabled) return
    const activeLeadId = typeof event.active.id === 'number' ? event.active.id : Number(event.active.id)
    if (!Number.isFinite(activeLeadId)) return
    const overId: DropTargetId =
      event.over == null
        ? null
        : typeof event.over.id === 'number'
          ? event.over.id
          : String(event.over.id)
    const nextStages = computeReorder(leads, activeLeadId, overId)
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
        {STAGES.map((stage) => (
          <KanbanColumn
            key={stage}
            stage={stage}
            leads={columns[stage]}
            onEdit={onEdit}
            onDelete={onDelete}
            onMove={handleMoveToStage}
            onAdd={onAdd}
            dragEnabled={dragEnabled}
            page={pageByStage[stage]}
            onPageChange={handlePageChange}
          />
        ))}
      </div>
      <DragOverlay>{activeLead ? <LeadCardOverlay lead={activeLead} /> : null}</DragOverlay>
    </DndContext>
  )
}
