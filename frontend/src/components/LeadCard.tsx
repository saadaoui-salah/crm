import type * as React from 'react'
import { useSortable } from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { Building2, GripVertical, Mail, MapPin, MoreHorizontal, Pencil, Phone, Trash2, User } from 'lucide-react'
import type { Lead, Stage } from '@/lib/types'
import { CONTACT_TYPE_LABELS } from '@/lib/constants'
import { cn } from '@/lib/utils'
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

export interface LeadCardProps {
  lead: Lead
  stages?: Stage[]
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
  stages,
  onEdit,
  onDelete,
  onMove,
  dragHandle,
}: {
  lead: Lead
  stages?: Stage[]
  onEdit?: (lead: Lead) => void
  onDelete?: (lead: Lead) => void
  onMove?: (lead: Lead, stage: Stage) => void
  dragHandle?: React.ReactNode
}) {
  const headline = lead.business_name || lead.company_name || lead.contact_name || 'Untitled lead'
  const subline = [lead.contact_name, lead.job_title].filter(Boolean).join(' · ')
  const location = [lead.city, lead.state_region, lead.country].filter(Boolean).join(', ')

  return (
    <div className="space-y-2.5">
      <div className="flex items-start gap-2">
        {dragHandle}
        <div className="min-w-0 flex-1">
          <p className="text-sm leading-snug font-medium break-words">{headline}</p>
          {subline && subline !== headline && (
            <p className="mt-0.5 truncate text-xs text-muted-foreground">{subline}</p>
          )}
        </div>
        <div className="flex shrink-0 items-center gap-0.5">
          {onMove && stages && stages.length > 0 && (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon-sm"
                  aria-label={`Move ${headline}`}
                >
                  <MoreHorizontal />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>Move to</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {stages
                  .filter((stage) => stage.id !== lead.stage)
                  .map((stage) => (
                    <DropdownMenuItem key={stage.id} onClick={() => onMove(lead, stage)}>
                      {stage.name}
                    </DropdownMenuItem>
                  ))}
              </DropdownMenuContent>
            </DropdownMenu>
          )}
          {onEdit && (
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label={`Edit ${headline}`}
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
              aria-label={`Delete ${headline}`}
              onClick={() => onDelete(lead)}
            >
              <Trash2 />
            </Button>
          )}
        </div>
      </div>

      {(lead.business_category || lead.contact_type || lead.company_size) && (
        <div className="flex flex-wrap items-center gap-1.5">
          {lead.business_category && (
            <Badge variant="secondary">{lead.business_category}</Badge>
          )}
          {lead.contact_type && (
            <Badge variant="outline">{CONTACT_TYPE_LABELS[lead.contact_type]}</Badge>
          )}
          {lead.company_size && <Badge variant="outline">{lead.company_size}</Badge>}
        </div>
      )}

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
        {location && (
          <p className="flex items-center gap-1.5 truncate">
            <MapPin className="size-3 shrink-0" />
            <span className="truncate">{location}</span>
          </p>
        )}
      </div>

      {(lead.website || lead.company_name || lead.linkedin_url) && (
        <div className="flex flex-wrap gap-2 border-t pt-2 text-xs text-muted-foreground">
          {lead.website && (
            <a
              href={webHref(lead.website)}
              target="_blank"
              rel="noreferrer noopener"
              className="inline-flex items-center gap-1 hover:underline"
            >
              <Building2 className="size-3" />
              Website
            </a>
          )}
          {lead.linkedin_url && (
            <a
              href={webHref(lead.linkedin_url)}
              target="_blank"
              rel="noreferrer noopener"
              className="inline-flex items-center gap-1 hover:underline"
            >
              <User className="size-3" />
              LinkedIn
            </a>
          )}
        </div>
      )}
    </div>
  )
}

export function LeadCard({
  lead,
  stages,
  onEdit,
  onDelete,
  onMove,
  dragEnabled = true,
}: LeadCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: lead.id,
    disabled: !dragEnabled,
  })

  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.4 : 1,
  }

  const headline = lead.business_name || lead.company_name || lead.contact_name || 'lead'
  const dragHandle = dragEnabled ? (
    <button
      type="button"
      className="mt-0.5 shrink-0 cursor-grab touch-none rounded-md p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring active:cursor-grabbing"
      aria-label={`Drag ${headline}`}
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
      className={cn(
        'rounded-xl border bg-card p-3 shadow-sm transition-shadow hover:shadow-md',
        isDragging && 'opacity-40',
      )}
      data-lead-id={lead.id}
    >
      <LeadCardContent
        lead={lead}
        stages={stages}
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
      <LeadCardContent lead={lead} />
    </div>
  )
}
