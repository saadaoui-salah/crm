import type { ContactType } from './types'

/** Palette used when creating a stage (or recoloring one to a preset). */
export const STAGE_COLOR_PALETTE = [
  '#3b82f6', // blue
  '#0ea5e9', // sky
  '#8b5cf6', // violet
  '#ec4899', // pink
  '#f59e0b', // amber
  '#f97316', // orange
  '#10b981', // emerald
  '#64748b', // slate
  '#ef4444', // red
  '#14b8a6', // teal
] as const

export const DEFAULT_STAGE_COLOR = STAGE_COLOR_PALETTE[0]

/** Pick the next palette color by creation index so columns stay distinct. */
export function stageColorForIndex(index: number): string {
  return STAGE_COLOR_PALETTE[index % STAGE_COLOR_PALETTE.length]
}

export const CONTACT_TYPES: { value: ContactType; label: string }[] = [
  { value: '', label: 'Not specified' },
  { value: 'owner', label: 'Owner' },
  { value: 'founder', label: 'Founder' },
  { value: 'manager', label: 'Manager' },
  { value: 'employee', label: 'Employee' },
]

export const CONTACT_TYPE_LABELS: Record<ContactType, string> = Object.fromEntries(
  CONTACT_TYPES.map((option) => [option.value, option.label]),
) as Record<ContactType, string>

export const COMPANY_SIZES: { value: string; label: string }[] = [
  { value: '', label: 'Not specified' },
  { value: '1-10', label: '1–10' },
  { value: '11-50', label: '11–50' },
  { value: '51-200', label: '51–200' },
  { value: '201-500', label: '201–500' },
  { value: '501-1000', label: '501–1000' },
  { value: '1000+', label: '1000+' },
]
