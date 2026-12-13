import { Search, X } from 'lucide-react'
import { hasActivePoolFilters, type PoolFilters } from '@/lib/leadPool'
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

interface ToggleProps {
  active: boolean
  label: string
  onClick: () => void
}

function Toggle({ active, label, onClick }: ToggleProps) {
  return (
    <Button
      type="button"
      variant={active ? 'default' : 'outline'}
      size="sm"
      aria-pressed={active}
      onClick={onClick}
    >
      {label}
    </Button>
  )
}

export interface LeadPoolFiltersProps {
  filters: PoolFilters
  categories: string[]
  onChange: (filters: PoolFilters) => void
  onReset: () => void
}

export function LeadPoolFilters({
  filters,
  categories,
  onChange,
  onReset,
}: LeadPoolFiltersProps) {
  const active = hasActivePoolFilters(filters)

  return (
    <div className="rounded-xl border bg-card p-3">
      <div className="flex flex-wrap items-end gap-2">
        <div className="flex min-w-48 flex-1 flex-col gap-1.5">
          <Label htmlFor="pool-search" className="text-xs">
            Search
          </Label>
          <div className="relative">
            <Search className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              id="pool-search"
              value={filters.search}
              placeholder="Contact, business, email, city…"
              className="pl-8"
              onChange={(event) => onChange({ ...filters, search: event.target.value })}
            />
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="pool-category" className="text-xs">
            Category
          </Label>
          <Select
            value={filters.category}
            onValueChange={(value) => onChange({ ...filters, category: value })}
          >
            <SelectTrigger id="pool-category" className="w-44" aria-label="Category">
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

        <div className="flex items-center gap-2">
          <Toggle
            active={filters.has_email}
            label="Has email"
            onClick={() => onChange({ ...filters, has_email: !filters.has_email })}
          />
          <Toggle
            active={filters.has_website}
            label="Has website"
            onClick={() => onChange({ ...filters, has_website: !filters.has_website })}
          />
          <Toggle
            active={filters.has_phone}
            label="Has phone"
            onClick={() => onChange({ ...filters, has_phone: !filters.has_phone })}
          />
        </div>

        {active && (
          <Button type="button" variant="ghost" size="sm" onClick={onReset}>
            <X />
            Reset
          </Button>
        )}
      </div>
    </div>
  )
}
