import request from '@/utils/http'

/** 景点列表项（与后端 /scenic/list 返回字段一致） */
export interface ScenicListItem {
  id: string
  name: string
  category: number
  summary?: string | null
  main_image?: string | null
  status: number
  ticket_price: number
  opening_hours?: string | null
  is_opening?: boolean
  fav_count?: number
  created_at?: string
  [key: string]: unknown
}

/** 列表查询参数 */
export interface ScenicListParams {
  name?: string
  category?: number | null
  /** 分类配置表 ID（与后端 category_config_id 一致） */
  category_config_id?: string | null
  status?: number | null
}

/** 获取景点列表（分页由前端处理，后端返回全量符合条件的数据） */
export function fetchScenicList(params?: ScenicListParams) {
  return request.get<ScenicListItem[]>({
    url: '/api/scenic/list',
    params: params || {}
  })
}

/** 保存/更新景点（管理员） */
export function saveScenic(data: Record<string, unknown>) {
  return request.post<null>({
    url: '/api/scenic/save',
    data
  })
}

/** 删除景点（软删除/下架） */
export function deleteScenic(id: string) {
  return request.delete<null>({
    url: `/api/scenic/${id}`
  })
}

/** 景点详情（含 description、images、交互统计与当前用户状态） */
export interface ScenicDetail {
  id: string
  name: string
  category: number
  summary?: string | null
  description?: string | null
  main_image?: string | null
  images?: string[]
  status: number
  ticket_price: number
  opening_hours?: string | null
  address?: string | null
  is_opening?: boolean
  created_at?: string
  like_count?: number
  collect_count?: number
  comment_count?: number
  is_liked?: boolean
  is_collected?: boolean
  is_disliked?: boolean
  [key: string]: unknown
}

/** 获取景点详情 */
export function fetchScenicDetail(id: string) {
  return request.get<ScenicDetail>({
    url: `/api/scenic/${id}`
  })
}

// ---------- 景点分类 ----------

export interface ScenicCategoryItem {
  id: string
  name: string
  icon?: string
  sort: number
  /** 0 隐藏 1 显示 */
  is_show?: number
  created_at?: string
  [key: string]: unknown
}

export interface CategorySaveParams {
  id?: string | null
  name: string
  icon?: string | null
  sort?: number
  is_show?: number
}

/** 获取景点分类列表 */
export function fetchScenicCategories() {
  return request.get<ScenicCategoryItem[]>({
    url: '/api/scenic/categories'
  })
}

/** 保存景点分类（新增/编辑） */
export function saveScenicCategory(data: CategorySaveParams) {
  return request.post<null>({
    url: '/api/scenic/category/save',
    data
  })
}

/** 删除景点分类 */
export function deleteScenicCategory(id: string) {
  return request.delete<null>({
    url: `/api/scenic/category/${id}`
  })
}
