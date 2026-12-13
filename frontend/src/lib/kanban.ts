import type { Lead, Priority, ProjectType, Source, Stage } from './types'
import { STAGES } from './types'
import type { StagesMap } from './api'

export const COLUMN_PREFIX = 'stage:'

export function columnId(stage: Stage): string {
  return `${COLUMN_PREFIX}${stage}`
}

function columnStage(id: string): Stage | null {
  if (!id.startsWith(COLUMN_PREFIX)) return null
  const stage = id.slice(COLUMN_PREFIX.length)
  return (STAGES as readonly string[]).includes(stage) ? (stage as Stage) : null
}

export function buildStagesMap(leads: Lead[]): StagesMap {
  const map = {} as StagesMap
  for (const stage of STAGES) {
    map[stage] = leads
      .filter((lead) => lead.stage === stage)
      .sort((a, b) => a.order - b.order || a.id - b.id)
      .map((lead) => lead.id)
  }
  return map
}

export function groupByStage(leads: Lead[]): Record<Stage, Lead[]> {
  const map = {} as Record<Stage, Lead[]>
  for (const stage of STAGES) map[stage] = []
  const leadById = new Map(leads.map((lead) => [lead.id, lead]))
  const idsByStage = buildStagesMap(leads)
  for (const stage of STAGES) {
    map[stage] = idsByStage[stage]
      .map((id) => leadById.get(id))
      .filter((lead): lead is Lead => lead != null)
  }
  return map
}

function cloneStages(stages: StagesMap): StagesMap {
  const next = {} as StagesMap
  for (const stage of STAGES) next[stage] = [...stages[stage]]
  return next
}

function stagesEqual(a: StagesMap, b: StagesMap): boolean {
  return STAGES.every(
    (stage) =>
      a[stage].length === b[stage].length && a[stage].every((id, i) => id === b[stage][i]),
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
 * after dragging `activeId` onto `overId` (a lead id or `stage:<stage>` column id).
 * Returns null when nothing would change.
 */
export function computeReorder(
  leads: Lead[],
  activeId: number,
  overId: DropTargetId,
): StagesMap | null {
  if (overId == null || overId === activeId) return null

  const current = buildStagesMap(leads)
  const sourceStage = STAGES.find((stage) => current[stage].includes(activeId))
  if (!sourceStage) return null

  const next = cloneStages(current)

  if (typeof overId === 'number') {
    const targetStage = STAGES.find((stage) => current[stage].includes(overId))
    if (!targetStage) return null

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
    if (!targetStage) return null

    if (sourceStage === targetStage) {
      const list = current[sourceStage]
      if (list[list.length - 1] === activeId) return null
      next[sourceStage] = [...list.filter((id) => id !== activeId), activeId]
    } else {
      next[sourceStage] = current[sourceStage].filter((id) => id !== activeId)
      next[targetStage] = [...current[targetStage], activeId]
    }
  } else {
    return null
  }

  return stagesEqual(current, next) ? null : next
}

export function applyStagesMap(leads: Lead[], stages: StagesMap): Lead[] {
  const updates = new Map<number, { stage: Stage; order: number }>()
  for (const stage of STAGES) {
    stages[stage].forEach((id, index) => updates.set(id, { stage, order: index }))
  }
  return leads.map((lead) => {
    const update = updates.get(lead.id)
    return update ? { ...lead, stage: update.stage, order: update.order } : lead
  })
}

export type StageFilter = Stage | 'all'
export type PriorityFilter = Priority | 'all'
export type SourceFilter = Source | 'all'
export type ProjectTypeFilter = ProjectType | 'all'

export interface FiltersState {
  search: string
  stage: StageFilter
  priority: PriorityFilter
  source: SourceFilter
  project_type: ProjectTypeFilter
}

export const EMPTY_FILTERS: FiltersState = {
  search: '',
  stage: 'all',
  priority: 'all',
  source: 'all',
  project_type: 'all',
}

export function hasActiveFilters(filters: FiltersState): boolean {
  return (
    filters.search.trim() !== '' ||
    filters.stage !== 'all' ||
    filters.priority !== 'all' ||
    filters.source !== 'all' ||
    filters.project_type !== 'all'
  )
}

export function filterLeads(leads: Lead[], filters: FiltersState): Lead[] {
  const search = filters.search.trim().toLowerCase()
  return leads.filter((lead) => {
    if (filters.stage !== 'all' && lead.stage !== filters.stage) return false
    if (filters.priority !== 'all' && lead.priority !== filters.priority) return false
    if (filters.source !== 'all' && lead.source !== filters.source) return false
    if (filters.project_type !== 'all' && lead.project_type !== filters.project_type) return false
    if (search) {
      const haystack = [
        lead.contact_name,
        lead.email,
        lead.phone,
        lead.company,
        lead.business_name,
        lead.project_title,
        lead.address,
        lead.business_category,
        lead.website,
        lead.notes,
      ]
        .join(' ')
        .toLowerCase()
      if (!haystack.includes(search)) return false
    }
    return true
  })
}
