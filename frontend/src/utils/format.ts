const parseDateValue = (value?: string | null) => {
  if (!value) return null
  const normalized = /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : `${value}Z`
  const parsed = new Date(normalized)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

export const formatDateTime = (value?: string | null) => {
  const parsed = parseDateValue(value)
  if (!parsed) return '-'
  return parsed.toLocaleString('zh-CN', { hour12: false })
}

export const formatDate = (value?: string | null) => {
  const parsed = parseDateValue(value)
  if (!parsed) return '-'
  return parsed.toLocaleDateString('zh-CN')
}

export const formatBytes = (bytes?: number | null) => {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let size = bytes
  let index = 0
  while (size >= 1024 && index < units.length - 1) {
    size /= 1024
    index += 1
  }
  return `${size.toFixed(index === 0 ? 0 : 1)} ${units[index]}`
}

export const formatPercent = (value?: number | null, digits = 2) => {
  if (value === null || value === undefined) return '-'
  return `${(value * 100).toFixed(digits)}%`
}
