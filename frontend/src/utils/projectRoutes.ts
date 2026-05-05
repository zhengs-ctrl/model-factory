import type { RouteLocationNormalizedLoaded, RouteLocationRaw } from 'vue-router'

export type ProjectWorkspaceSection =
  | 'overview'
  | 'evaluations'
  | 'models'
  | 'deployments'
  | 'applications'
  | 'monitoring'
  | 'settings'
  | 'reports'

const parsePositiveNumber = (value: unknown): number | undefined => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

export const resolveProjectIdFromRoute = (route: RouteLocationNormalizedLoaded): number | undefined => {
  return (
    parsePositiveNumber(route.params.projectId) ??
    parsePositiveNumber(route.params.id) ??
    parsePositiveNumber(route.query.project_id)
  )
}

export const resolveTaskIdFromRoute = (route: RouteLocationNormalizedLoaded): number | undefined => {
  return parsePositiveNumber(route.params.taskId) ?? parsePositiveNumber(route.query.task_id)
}

export const isProjectWorkspaceRoute = (route: RouteLocationNormalizedLoaded): boolean => {
  return route.path.startsWith('/projects/') && route.path !== '/projects'
}

export const buildProjectWorkspacePath = (
  projectId: number | string,
  section: ProjectWorkspaceSection = 'overview',
): string => `/projects/${projectId}/${section}`

export const buildProjectWorkspaceLocation = (
  projectId: number | string,
  section: ProjectWorkspaceSection = 'overview',
  query?: Record<string, string | number | undefined | null>,
): RouteLocationRaw => {
  const nextQuery = Object.fromEntries(
    Object.entries(query || {}).filter(([, value]) => value !== undefined && value !== null && value !== ''),
  )
  return {
    path: buildProjectWorkspacePath(projectId, section),
    query: nextQuery,
  }
}

export const buildProjectDatasetCenterLocation = (
  projectId: number | string,
  query?: Record<string, string | number | undefined | null>,
): RouteLocationRaw => {
  const nextQuery = Object.fromEntries(
    Object.entries({
      project_id: String(projectId),
      ...(query || {}),
    }).filter(([, value]) => value !== undefined && value !== null && value !== ''),
  )
  return {
    path: '/datasets',
    query: nextQuery,
  }
}

export const buildProjectTrainingCenterLocation = (
  projectId: number | string,
  query?: Record<string, string | number | undefined | null>,
): RouteLocationRaw => {
  const nextQuery = Object.fromEntries(
    Object.entries({
      project_id: String(projectId),
      ...(query || {}),
    }).filter(([, value]) => value !== undefined && value !== null && value !== ''),
  )
  return {
    path: '/training',
    query: nextQuery,
  }
}
