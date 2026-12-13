import type * as React from 'react'
import { useSortable } from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import {
  Calendar,
  GripVertical,
  Mail,
  MapPin,
  MoreHorizontal,
  Pencil,
  Phone,
  Star,
  Trash2,
} from 'lucide-react'
import type { Lead, Priority, Stage } from '@/lib/types'
import { PRIORITY_LABELS, PROJECT_TYPE_LABELS, SOURCE_LABELS, STAGE_LABELS, STAGES } from '@/lib/types'
import { cn } from '@/lib/utils'
import { formatCurrency, formatDate, isOverdue } from '@/lib/format'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

const PRIORITY_CLASS_NAMES: Record<Priority, string> = {
  high:
    'border-red-200 bg-red-100 text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300',
  medium:
    'border-amber-200 bg-amber-100 text-amber-700 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-300',
  low:
    'border-emerald-200 bg-emerald-100 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300',
}

export interface LeadCardProps {
  lead: Lead
  onEdit?: (lead: Lead) => void
  onDelete?: (lead: Lead) => void
  onMove?: (lead: Lead, stage: Stage) => void
  dragEnabled?: boolean
}

function webHref(value: string): string {
  return /^https?:\/\//i.test(value) ? value : `https://${value}`
}

export function LeadCardContent({
  lead,
  onEdit,
  onDelete,
  onMove,
  dragHandle,
}: {
  lead: Lead
  onEdit?: (lead: Lead) => void
  onDelete?: (lead: Lead) => void
  onMove?: (lead: Lead, stage: Stage) => void
  dragHandle?: React.ReactNode
}) {
  const displayName = lead.business_name || lead.company || ''
  const overdue =
    isOverdue(lead.due_date) && lead.stage !== 'won' && lead.stage !== 'lost'

  return (
    <div className="space-y-2.5">
      <div className="flex items-start gap-2">
        {dragHandle}
        <div className="min-w-0 flex-1">
          <p className="text-sm leading-snug font-medium break-words">
            {lead.project_title || 'Untitled project'}
          </p>
          <p className="mt-0.5 truncate text-xs text-muted-foreground">
            {lead.contact_name || 'No contact name'}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-0.5">
          {onMove && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon-sm"
                  aria-label={`Move ${lead.project_title || lead.contact_name || 'lead'}`}
                >
                  <MoreHorizontal />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>Move to</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {STAGES.filter((stage) => stage !== lead.stage).map((stage) => (
                  <DropdownMenuItem key={stage} onClick={() => onMove(lead, stage)}>
                    {STAGE_LABELS[stage]}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          )}
          {onEdit && (
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label={`Edit ${lead.project_title || 'lead'}`}
              onClick={() => onEdit(lead)}
            >
              <Pencil />
            </Button>
          )}
          {onDelete && (
            <Button
              variant="ghost"
              size="icon-sm"
              className="text-destructive hover:text-destructive"
              aria-label={`Delete ${lead.project_title || 'lead'}`}
              onClick={() => onDelete(lead)}
            >
              <Trash2 />
            </Button>
          )}
        </div>
      </div>

      {(displayName || lead.business_category) && (
        <p className="truncate text-xs text-muted-foreground">
          {[displayName, lead.business_category].filter(Boolean).join(' · ')}
        </p>
      )}

      <div className="flex flex-wrap items-center gap-1.5">
        <Badge variant="outline" className={PRIORITY_CLASS_NAMES[lead.priority]}>
          {PRIORITY_LABELS[lead.priority] ?? lead.priority}
        </Badge>
        <Badge variant="secondary">
          {PROJECT_TYPE_LABELS[lead.project_type] ?? lead.project_type}
        </Badge>
        <Badge variant="outline">{SOURCE_LABELS[lead.source] ?? lead.source}</Badge>
      </div>

      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="font-semibold tabular-nums">{formatCurrency(lead.budget)}</span>
        {lead.due_date && (
          <span
            className={cn(
              'inline-flex items-center gap-1 text-muted-foreground',
              overdue && 'text-destructive',
            )}
          >
            <Calendar className="size-3" />
            {formatDate(lead.due_date)}
          </span>
        )}
      </div>

      {(lead.email || lead.phone) && (
        <div className="space-y-1 text-xs text-muted-foreground">
          {lead.email && (
            <p className="flex items-center gap-1.5 truncate">
              <Mail className="size-3 shrink-0" />
              <a href={`mailto:${lead.email}`} className="truncate hover:underline">
                {lead.email}
              </a>
            </p>
          )}
          {lead.phone && (
            <p className="flex items-center gap-1.5 truncate">
              <Phone className="size-3 shrink-0" />
              <a href={`tel:${lead.phone}`} className="truncate hover:underline">
                {lead.phone}
              </a>
            </p>
          )}
        </div>
      )}

      {(lead.address || lead.website || lead.google_maps_url || lead.rating !== null) && (
        <div className="space-y-1 border-t pt-2 text-xs text-muted-foreground">
          {lead.rating !== null && (
            <p className="flex items-center gap-1.5">
              <Star className="size-3 shrink-0 fill-amber-400 text-amber-400" />
              <span>
                {lead.rating.toFixed(1)}
                {lead.reviews_count !== null && ` (${lead.reviews_count} reviews)`}
              </span>
            </p>
          )}
          {lead.address && (
            <p className="flex items-center gap-1.5 truncate">
              <MapPin className="size-3 shrink-0" />
              <span className="truncate">{lead.address}</span>
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            {lead.website && (
              <a
                href={webHref(lead.website)}
                target="_blank"
                rel="noreferrer noopener"
                className="hover:underline"
              >
                Website
              </a>
            )}
            {lead.google_maps_url && (
              <a
                href={lead.google_maps_url}
                target="_blank"
                rel="noreferrer noopener"
                className="hover:underline"
              >
                Google Maps
              </a>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export function LeadCard({ lead, onEdit, onDelete, onMove, dragEnabled = true }: LeadCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: lead.id,
    disabled: !dragEnabled,
  })

  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
  }

  const dragHandle = dragEnabled ? (
    <button
      type="button"
      className="mt-0.5 shrink-0 cursor-grab touch-none rounded-md p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring active:cursor-grabbing"
      aria-label={`Drag ${lead.project_title || lead.contact_name || 'lead'}`}
      {...attributes}
      {...listeners}
    >
      <GripVertical className="size-4" />
    </button>
  ) : (
    <span className="mt-0.5 shrink-0 p-0.5 text-muted-foreground/50">
      <GripVertical className="size-4" />
    </span>
  )

  return (
    <div
      ref={setNodeRef}
      style={style}
      className="rounded-xl border bg-card p-3 shadow-sm transition-shadow hover:shadow-md"
      data-lead-id={lead.id}
    >
      <LeadCardContent
        lead={lead}
        onEdit={onEdit}
        onDelete={onDelete}
        onMove={onMove}
        dragHandle={dragHandle}
      />
    </div>
  )
}

export function LeadCardOverlay({ lead }: { lead: Lead }) {
  return (
    <div className="w-72 rotate-2 rounded-xl border bg-card p-3 shadow-lg">
      <LeadCardContent
        lead={lead}
        dragHandle={
          <span className="mt-0.5 shrink-0 p-0.5 text-muted-foreground">
            <GripVertical className="size-4" />
          </span>
        }
      />
    </div>
  )
}
