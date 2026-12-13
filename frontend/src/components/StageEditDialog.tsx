import type * as React from 'react'
import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import type { Stage, StageInput } from '@/lib/types'
import { STAGE_COLOR_PALETTE } from '@/lib/constants'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

export interface StageEditDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** null = create mode. */
  stage: Stage | null
  /** Next palette color to preselect in create mode. */
  defaultColor: string
  onSubmit: (values: StageInput) => Promise<void>
}

/**
 * Shared dialog for creating a stage or renaming / recoloring an existing one.
 */
export function StageEditDialog({
  open,
  onOpenChange,
  stage,
  defaultColor,
  onSubmit,
}: StageEditDialogProps) {
  const [name, setName] = useState(stage?.name ?? '')
  const [color, setColor] = useState(stage?.color ?? defaultColor)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!open) return
    setName(stage?.name ?? '')
    setColor(stage?.color ?? defaultColor)
    setError(null)
  }, [open, stage, defaultColor])

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) {
      setError('Stage name is required.')
      return
    }
    if (trimmed.length > 100) {
      setError('Stage name must be 100 characters or fewer.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await onSubmit({ name: trimmed, color })
      onOpenChange(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.')
      toast.error(err instanceof Error ? err.message : 'Something went wrong.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{stage ? 'Edit stage' : 'Add stage'}</DialogTitle>
          <DialogDescription>
            {stage
              ? 'Rename the stage or pick a new column color.'
              : 'Name the new stage and choose its color.'}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="stage-name">Stage name</Label>
            <Input
              id="stage-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Qualified"
              maxLength={100}
              autoFocus
              aria-invalid={!!error}
            />
            {error && <p className="text-sm text-destructive">{error}</p>}
          </div>

          <div className="space-y-1.5">
            <Label>Color</Label>
            <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Stage color">
              {STAGE_COLOR_PALETTE.map((swatch) => (
                <button
                  key={swatch}
                  type="button"
                  role="radio"
                  aria-checked={color === swatch}
                  aria-label={`Color ${swatch}`}
                  onClick={() => setColor(swatch)}
                  className={cn(
                    'size-7 rounded-full transition-transform hover:scale-110',
                    color === swatch && 'ring-2 ring-ring ring-offset-2 ring-offset-background',
                  )}
                  style={{ backgroundColor: swatch }}
                />
              ))}
            </div>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Saving…' : stage ? 'Save changes' : 'Create stage'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
