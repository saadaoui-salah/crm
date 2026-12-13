/** Server-side filter state for GET /api/leads/pool/. */
export interface PoolFilters {
  category: string
  has_email: boolean
  has_website: boolean
  has_phone: boolean
  search: string
}

export const EMPTY_POOL_FILTERS: PoolFilters = {
  category: 'all',
  has_email: false,
  has_website: false,
  has_phone: false,
  search: '',
}

export function hasActivePoolFilters(filters: PoolFilters): boolean {
  return (
    filters.category !== 'all' ||
    filters.has_email ||
    filters.has_website ||
    filters.has_phone ||
    filters.search.trim() !== ''
  )
}
