import { Search, X } from 'lucide-react'
import type { FiltersState } from '@/lib/kanban'
import { EMPTY_FILTERS, hasActiveFilters } from '@/lib/kanban'
import type { Stage } from '@/lib/types'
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
  stages: Stage[]
  categories: string[]
}

function Toggle({
  id,
  label,
  checked,
  onChange,
}: {
  id: string
  label: string
  checked: boolean
  onChange: (checked: boolean) => void
}) {
  return (
    <label
      htmlFor={id}
      className="flex h-9 cursor-pointer items-center gap-2 rounded-lg border px-3 text-sm"
    >
      <input
        id={id}
        type="checkbox"
        className="size-4 accent-primary"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      {label}
    </label>
  )
}

export function Filters({
  filters,
  onChange,
  shownCount,
  totalCount,
  stages,
  categories,
}: FiltersProps) {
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
              placeholder="Name, business, email, city…"
              className="pl-8"
            />
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filter-stage">Stage</Label>
          <Select
            value={String(filters.stage)}
            onValueChange={(value) =>
              onChange({ ...filters, stage: value === 'all' ? 'all' : Number(value) })
            }
          >
            <SelectTrigger id="filter-stage" className="w-44">
              <SelectValue placeholder="All stages" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All stages</SelectItem>
              {stages.map((stage) => (
                <SelectItem key={stage.id} value={String(stage.id)}>
                  {stage.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="filter-category">Category</Label>
          <Select
            value={filters.category}
            onValueChange={(value) => onChange({ ...filters, category: value })}
          >
            <SelectTrigger id="filter-category" className="w-44">
              <SelectValue placeholder="All categories" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All categories</SelectItem>
              {categories.map((category) => (
                <SelectItem key={category} value={category}>
                  {category}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Toggle
          id="filter-has-email"
          label="Has email"
          checked={filters.has_email}
          onChange={(checked) => onChange({ ...filters, has_email: checked })}
        />
        <Toggle
          id="filter-has-website"
          label="Has website"
          checked={filters.has_website}
          onChange={(checked) => onChange({ ...filters, has_website: checked })}
        />
        <Toggle
          id="filter-has-phone"
          label="Has phone"
          checked={filters.has_phone}
          onChange={(checked) => onChange({ ...filters, has_phone: checked })}
        />

        {active && (
          <Button variant="ghost" size="sm" onClick={() => onChange({ ...EMPTY_FILTERS })}>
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
