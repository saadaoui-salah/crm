import { Search, X } from 'lucide-react'
import type { FiltersState } from '@/lib/kanban'
import { hasActiveFilters } from '@/lib/kanban'
import {
  PRIORITY_LABELS,
  PROJECT_TYPE_LABELS,
  PROJECT_TYPES,
  PRIORITIES,
  SOURCES,
  SOURCE_LABELS,
  STAGES,
  STAGE_LABELS,
  type Priority,
  type ProjectType,
  type Source,
  type Stage,
} from '@/lib/types'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

export interface FiltersProps {
  filters: FiltersState
  onChange: (filters: FiltersState) => void
  shownCount: number
  totalCount: number
}

export function Filters({ filters, onChange, shownCount, totalCount }: FiltersProps) {
  const active = hasActiveFilters(filters)

  return (
    <div className="rounded-xl border bg-card p-4">
      <div className="flex flex-wrap items-end gap-3">
        <div className="flex min-w-48 flex-1 flex-col gap-1.5">
          <Label htmlFor="filter-search">Search</Label>
          <div className="relative">
            <Search className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              id="filter-search"
              value={filters.search}
              onChange={(e) => onChange({ ...filters, search: e.target.value })}
              placeholder="Name, company, email, project…"
              className="pl-8"
            />
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filter-stage">Stage</Label>
          <Select
            value={filters.stage}
            onValueChange={(value) =>
              onChange({ ...filters, stage: value as FiltersState['stage'] })
            }
          >
            <SelectTrigger id="filter-stage" className="w-40">
              <SelectValue placeholder="All stages" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All stages</SelectItem>
              {STAGES.map((stage: Stage) => (
                <SelectItem key={stage} value={stage}>
                  {STAGE_LABELS[stage]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filter-priority">Priority</Label>
          <Select
            value={filters.priority}
            onValueChange={(value) =>
              onChange({ ...filters, priority: value as FiltersState['priority'] })
            }
          >
            <SelectTrigger id="filter-priority" className="w-36">
              <SelectValue placeholder="All priorities" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All priorities</SelectItem>
              {PRIORITIES.map((priority: Priority) => (
                <SelectItem key={priority} value={priority}>
                  {PRIORITY_LABELS[priority]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filter-source">Source</Label>
          <Select
            value={filters.source}
            onValueChange={(value) =>
              onChange({ ...filters, source: value as FiltersState['source'] })
            }
          >
            <SelectTrigger id="filter-source" className="w-40">
              <SelectValue placeholder="All sources" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All sources</SelectItem>
              {SOURCES.map((source: Source) => (
                <SelectItem key={source} value={source}>
                  {SOURCE_LABELS[source]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filter-project-type">Project type</Label>
          <Select
            value={filters.project_type}
            onValueChange={(value) =>
              onChange({ ...filters, project_type: value as FiltersState['project_type'] })
            }
          >
            <SelectTrigger id="filter-project-type" className="w-44">
              <SelectValue placeholder="All types" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All types</SelectItem>
              {PROJECT_TYPES.map((type: ProjectType) => (
                <SelectItem key={type} value={type}>
                  {PROJECT_TYPE_LABELS[type]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {active && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() =>
              onChange({ search: '', stage: 'all', priority: 'all', source: 'all', project_type: 'all' })
            }
          >
            <X />
            Clear
          </Button>
        )}
      </div>

      <p className="mt-3 text-xs text-muted-foreground">
        Showing {shownCount} of {totalCount} leads
      </p>
    </div>
  )
}
