import type { Lead, Stage } from './types'
import type { StagesMap } from './api'

export const COLUMN_PREFIX = 'stage:'

export function columnId(stageId: number): string {
  return `${COLUMN_PREFIX}${stageId}`
}

function columnStage(id: string): number | null {
  if (!id.startsWith(COLUMN_PREFIX)) return null
  const parsed = Number(id.slice(COLUMN_PREFIX.length))
  return Number.isInteger(parsed) ? parsed : null
}

export function buildStagesMap(leads: Lead[], stageIds: readonly number[]): StagesMap {
  const map: StagesMap = {}
  for (const id of stageIds) {
    map[id] = leads
      .filter((lead) => lead.stage === id)
      .sort((a, b) => a.order - b.order || a.id - b.id)
      .map((lead) => lead.id)
  }
  return map
}

export function groupByStage(leads: Lead[], stageIds: readonly number[]): Record<number, Lead[]> {
  const map: Record<number, Lead[]> = {}
  for (const id of stageIds) map[id] = []
  const leadById = new Map(leads.map((lead) => [lead.id, lead]))
  const idsByStage = buildStagesMap(leads, stageIds)
  for (const id of stageIds) {
    map[id] = idsByStage[id]
      .map((leadId) => leadById.get(leadId))
      .filter((lead): lead is Lead => lead != null)
  }
  return map
}

function cloneStages(stages: StagesMap, stageIds: readonly number[]): StagesMap {
  const next: StagesMap = {}
  for (const id of stageIds) next[id] = [...(stages[id] ?? [])]
  return next
}

function stagesEqual(a: StagesMap, b: StagesMap, stageIds: readonly number[]): boolean {
  return stageIds.every(
    (id) =>
      (a[id] ?? []).length === (b[id] ?? []).length &&
      (a[id] ?? []).every((leadId, i) => leadId === b[id][i]),
  )
}

function arrayMove<T>(list: T[], fromIndex: number, toIndex: number): T[] {
  const copy = [...list]
  const [item] = copy.splice(fromIndex, 1)
  copy.splice(toIndex, 0, item)
  return copy
}

export type DropTargetId = string | number | null

/**
 * Compute the complete reorder payload for POST /api/leads/reorder/
 * after dragging `activeId` onto `overId` (a lead id or `stage:<id>` column id).
 * Returns null when nothing would change.
 */
export function computeReorder(
  leads: Lead[],
  activeId: number,
  overId: DropTargetId,
  stageIds: readonly number[],
): StagesMap | null {
  if (overId == null || overId === activeId) return null

  const current = buildStagesMap(leads, stageIds)
  const sourceStage = stageIds.find((id) => current[id].includes(activeId))
  if (sourceStage == null) return null

  const next = cloneStages(current, stageIds)

  if (typeof overId === 'number') {
    const targetStage = stageIds.find((id) => current[id].includes(overId))
    if (targetStage == null) return null

    if (sourceStage === targetStage) {
      const list = current[sourceStage]
      const fromIndex = list.indexOf(activeId)
      const toIndex = list.indexOf(overId)
      if (fromIndex === -1 || toIndex === -1 || fromIndex === toIndex) return null
      next[sourceStage] = arrayMove(list, fromIndex, toIndex)
    } else {
      next[sourceStage] = current[sourceStage].filter((id) => id !== activeId)
      const targetList = [...current[targetStage]]
      const insertAt = targetList.indexOf(overId)
      targetList.splice(insertAt === -1 ? targetList.length : insertAt, 0, activeId)
      next[targetStage] = targetList
    }
  } else if (typeof overId === 'string') {
    const targetStage = columnStage(overId)
    if (targetStage == null || !stageIds.includes(targetStage)) return null

    if (sourceStage === targetStage) {
      const list = current[sourceStage]
      if (list[list.length - 1] === activeId) return null
      next[sourceStage] = [...list.filter((id) => id !== activeId), activeId]
    } else {
      next[sourceStage] = current[sourceStage].filter((id) => id !== activeId)
      next[targetStage] = [...(current[targetStage] ?? []), activeId]
    }
  } else {
    return null
  }

  return stagesEqual(current, next, stageIds) ? null : next
}

export function applyStagesMap(leads: Lead[], stages: StagesMap): Lead[] {
  const updates = new Map<number, { stage: number; order: number }>()
  for (const [stageKey, ids] of Object.entries(stages)) {
    const stage = Number(stageKey)
    ids.forEach((id, index) => updates.set(id, { stage, order: index }))
  }
  return leads.map((lead) => {
    const update = updates.get(lead.id)
    return update ? { ...lead, stage: update.stage, order: update.order } : lead
  })
}

export type StageFilter = number | 'all'

export interface FiltersState {
  search: string
  stage: StageFilter
  category: string
  has_email: boolean
  has_website: boolean
  has_phone: boolean
}

export const EMPTY_FILTERS: FiltersState = {
  search: '',
  stage: 'all',
  category: 'all',
  has_email: false,
  has_website: false,
  has_phone: false,
}

export function hasActiveFilters(filters: FiltersState): boolean {
  return (
    filters.search.trim() !== '' ||
    filters.stage !== 'all' ||
    filters.category !== 'all' ||
    filters.has_email ||
    filters.has_website ||
    filters.has_phone
  )
}

export function filterLeads(leads: Lead[], filters: FiltersState): Lead[] {
  const search = filters.search.trim().toLowerCase()
  return leads.filter((lead) => {
    if (filters.stage !== 'all' && lead.stage !== filters.stage) return false
    if (filters.category !== 'all' && lead.business_category !== filters.category) return false
    if (filters.has_email && !lead.email.trim()) return false
    if (filters.has_website && !lead.website.trim()) return false
    if (filters.has_phone && !lead.phone.trim()) return false
    if (search) {
      const haystack = [
        lead.contact_name,
        lead.job_title,
        lead.email,
        lead.phone,
        lead.business_name,
        lead.company_name,
        lead.business_category,
        lead.description,
        lead.website,
        lead.city,
        lead.country,
      ]
        .join(' ')
        .toLowerCase()
      if (!haystack.includes(search)) return false
    }
    return true
  })
}

/** Sorted stage list helper used across the pipeline UI. */
export function sortedStages(stages: Stage[]): Stage[] {
  return [...stages].sort((a, b) => a.position - b.position)
}
