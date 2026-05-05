// 通用分页
export interface Paginated<T> {
  total: number
  items: T[]
}

// API 响应
export interface ApiResponse<T = any> {
  code: number
  data: T
  message?: string
}
