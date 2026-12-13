import { useDroppable } from '@dnd-kit/core'
import { SortableContext, verticalListSortingStrategy } from '@dnd-kit/sortable'
import { Inbox, Plus } from 'lucide-react'
import type { Lead, Stage } from '@/lib/types'
import { columnId } from '@/lib/kanban'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { LeadCard } from '@/components/LeadCard'
import { StageHeaderMenu } from '@/components/StageHeaderMenu'

const PAGE_SIZE = 12

export interface KanbanColumnProps {
  stage: Stage
  /** All stages, passed through for the lead "move to" menu. */
  stages: Stage[]
  leads: Lead[]
  onEdit: (lead: Lead) => void
  onDelete: (lead: Lead) => void
  onMove?: (lead: Lead, stage: Stage) => void
  onAdd?: (stage: Stage) => void
  onEditStage?: (stage: Stage) => void
  onDeleteStage?: (stage: Stage) => void
  dragEnabled?: boolean
  page?: number
  onPageChange?: (stage: Stage, page: number) => void
}

export function KanbanColumn({
  stage,
  stages,
  leads,
  onEdit,
  onDelete,
  onMove,
  onAdd,
  onEditStage,
  onDeleteStage,
  dragEnabled = true,
  page = 0,
  onPageChange,
}: KanbanColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id: columnId(stage.id), disabled: !dragEnabled })
  const pageCount = Math.max(1, Math.ceil(leads.length / PAGE_SIZE))
  const safePage = Math.min(Math.max(0, page), pageCount - 1)
  const pageStart = safePage * PAGE_SIZE
  const pageLeads = leads.slice(pageStart, pageStart + PAGE_SIZE)
  const pageEnd = Math.min(leads.length, pageStart + PAGE_SIZE)

  return (
    <section className="flex w-72 shrink-0 flex-col rounded-xl border bg-muted/40">
      <header className="flex items-center justify-between gap-2 border-b px-3 py-2.5">
        <div className="flex min-w-0 items-center gap-2">
          <span
            className="size-2.5 shrink-0 rounded-full"
            style={{ backgroundColor: stage.color }}
            aria-hidden
          />
          <h3 className="truncate text-sm font-semibold" title={stage.name}>
            {stage.name}
          </h3>
          <Badge variant="secondary" className="px-1.5 py-0 text-xs">
            {leads.length}
          </Badge>
        </div>
        <div className="flex shrink-0 items-center gap-0.5">
          {onAdd && (
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label={`Add lead to ${stage.name}`}
              onClick={() => onAdd(stage)}
            >
              <Plus />
            </Button>
          )}
          {onEditStage && onDeleteStage && (
            <StageHeaderMenu
              stage={stage}
              leadCount={leads.length}
              onEdit={onEditStage}
              onDelete={onDeleteStage}
            />
          )}
        </div>
      </header>

      <div className="flex items-center justify-end px-3 py-1.5 text-xs text-muted-foreground">
        {isOver && dragEnabled && <span className="text-primary">Drop here</span>}
      </div>

      <SortableContext items={pageLeads.map((lead) => lead.id)} strategy={verticalListSortingStrategy}>
        <div
          ref={setNodeRef}
          role="region"
          aria-label={`${stage.name} drop zone`}
          className={cn(
            'flex min-h-32 flex-1 flex-col gap-2 p-2 pt-0',
            isOver && dragEnabled && 'rounded-lg bg-accent/50',
          )}
        >
          {leads.length === 0 ? (
            <div className="flex flex-1 flex-col items-center justify-center gap-1 rounded-lg border border-dashed py-8 text-center text-xs text-muted-foreground">
              <Inbox className="size-4" />
              No leads
            </div>
          ) : (
            pageLeads.map((lead) => (
              <LeadCard
                key={lead.id}
                lead={lead}
                stages={stages}
                onEdit={onEdit}
                onDelete={onDelete}
                onMove={onMove}
                dragEnabled={dragEnabled}
              />
            ))
          )}
        </div>
      </SortableContext>

      {leads.length > PAGE_SIZE && (
        <div className="space-y-2 border-t p-2">
          <p className="text-center text-xs text-muted-foreground">
            {pageStart + 1}-{pageEnd} of {leads.length}
          </p>
          <div className="flex items-center justify-between gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              aria-label={`Previous page in ${stage.name}`}
              disabled={safePage === 0}
              onClick={() => onPageChange?.(stage, safePage - 1)}
            >
              Previous
            </Button>
            <span className="text-xs text-muted-foreground" aria-live="polite">
              {safePage + 1} / {pageCount}
            </span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              aria-label={`Next page in ${stage.name}`}
              disabled={safePage >= pageCount - 1}
              onClick={() => onPageChange?.(stage, safePage + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </section>
  )
}
