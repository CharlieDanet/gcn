/**
 * 乡村旅游智能推荐 - 首页推荐接口
 * 请求方法：GET，参数通过 params 传递；后端返回 code: 200 表示成功
 */

import request from '@/utils/http'

export interface RecommendScenicItem {
  data: {
    id?: string
    name?: string
    summary?: string
    category?: number | string
    [key: string]: any
  }
  reason: string
}

export interface RecommendHomeData {
  environment?: Record<string, unknown>
  ai_personal: RecommendScenicItem[]
  popular_rank: RecommendScenicItem[]
  most_favorited: RecommendScenicItem[]
  hidden_gems: RecommendScenicItem[]
}

/** 后端成功码（与 request 拦截器 ApiStatus.success = 200 一致） */
const BACKEND_SUCCESS_CODE = 200

/**
 * 首页综合推荐（猜你喜欢、热门榜、收藏榜、宝藏冷门）
 * GET /api/recommend/home，经 /api 代理 rewrite 后后端收到 /recommend/home；参数通过 params 传递
 * @param user_id 当前用户 ID（可选，无则仅返回榜单）
 */
export const fetchRecommendHome = (user_id?: string) => {
  return request.get<RecommendHomeData>({
    url: '/api/recommend/home',
    params: user_id ? { user_id } : {},
    showErrorMessage: false
  })
}

/** 判断推荐接口返回是否为成功（兼容 code 0 或 200） */
export function isRecommendSuccess(
  res: unknown
): res is { code: number; data: RecommendHomeData } {
  if (!res || typeof res !== 'object' || !('data' in res)) return false
  const r = res as { code?: number; data?: unknown }
  return (r.code === BACKEND_SUCCESS_CODE || r.code === 0) && r.data != null
}

/** AI 摘要生成接口返回 */
export interface GenerateSummaryData {
  summary: string
}

/**
 * 免鉴权 AI 摘要生成（开源 Mock 方案）
 * GET /api/recommend/generate-summary?scenic_name=xxx
 */
export const fetchGenerateSummary = (scenic_name: string) =>
  request.get<GenerateSummaryData>({
    url: '/api/recommend/generate-summary',
    params: { scenic_name }
  })
