import request from '@/utils/http'

export interface CmsCategoryItem {
  id: string
  name: string
  icon?: string
  sort: number
  /** 规范为 0 | 1 */
  is_show: 0 | 1
  created_at?: string
  [key: string]: unknown
}

/** 将接口任意值规范为 0 | 1 */
export function normalizeIsShow(v: unknown): 0 | 1 {
  return Number(v) === 0 ? 0 : 1
}

export async function listCategories(): Promise<CmsCategoryItem[]> {
  const res = await request.get<CmsCategoryItem[]>({
    url: '/api/scenic/categories'
  })
  const rows = Array.isArray(res.data) ? res.data : []
  return rows.map((row) => ({
    ...row,
    is_show: normalizeIsShow(row.is_show)
  }))
}

export function saveCategory(data: {
  id?: string | null
  name: string
  icon?: string | null
  sort?: number
  is_show: 0 | 1
}) {
  return request.post<null>({
    url: '/api/scenic/category/save',
    data: {
      id: data.id || undefined,
      name: data.name.trim(),
      icon: data.icon?.trim() || undefined,
      sort: data.sort ?? 0,
      is_show: normalizeIsShow(data.is_show)
    }
  })
}

export function deleteCategory(id: string) {
  return request.delete<null>({
    url: `/api/scenic/category/${id}`
  })
}
