import { MoreHorizontal, Pencil, Plus, Trash2 } from 'lucide-react'
import type { Stage } from '@/lib/types'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

export interface StageHeaderMenuProps {
  stage: Stage
  /** Local lead count for this column (falls back to API lead_count). */
  leadCount: number
  onEdit: (stage: Stage) => void
  onDelete: (stage: Stage) => void
}

/**
 * Dropdown on a kanban column header: rename/recolor and delete the stage.
 * Delete is attempted even when leads exist so the backend's
 * 400 {"detail": "Stage has N leads"} can be surfaced as a toast by the caller.
 */
export function StageHeaderMenu({ stage, leadCount, onEdit, onDelete }: StageHeaderMenuProps) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label={`Stage options for ${stage.name}`}
        >
          <MoreHorizontal />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel className="truncate">{stage.name}</DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => onEdit(stage)}>
          <Pencil />
          Rename / recolor
        </DropdownMenuItem>
        <DropdownMenuItem
          className="text-destructive focus:text-destructive"
          onClick={() => onDelete(stage)}
        >
          <Trash2 />
          Delete stage{leadCount > 0 ? ` (${leadCount})` : ''}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

export interface AddStageButtonProps {
  onClick: () => void
}

export function AddStageButton({ onClick }: AddStageButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex w-72 shrink-0 flex-col items-center justify-center gap-2 rounded-xl border border-dashed bg-muted/20 py-8 text-sm text-muted-foreground transition-colors hover:border-primary/40 hover:bg-muted/50 hover:text-foreground"
    >
      <Plus className="size-5" />
      Add stage
    </button>
  )
}
