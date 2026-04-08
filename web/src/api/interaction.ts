import request from '@/utils/http'

/** 行为类型：1 收藏 2 评价 5 点赞 11 不感兴趣 */
export const ActionType = {
  FAVORITE: 1,
  RATING: 2,
  LIKE: 5,
  DISLIKE: 11
} as const

/** 发表交互（点赞/收藏/不感兴趣/评价） */
export function postInteraction(params: {
  scenic_id: string
  action_type: number
  content?: string
  rating?: number
  parent_id?: string
}) {
  return request.post<{ id?: string; is_valid?: boolean }>({
    url: '/api/interaction/post',
    data: params
  })
}

/** 评论树节点（初评 + 追评） */
export interface CommentItem {
  id: string
  username?: string
  content?: string | null
  rating?: number | null
  created_at?: string
  follow_ups?: CommentItem[]
  [key: string]: unknown
}

/** 获取景点评论树 */
export function fetchCommentTree(scenic_id: string) {
  return request.get<CommentItem[]>({
    url: `/api/interaction/comments/${scenic_id}`
  })
}

// ---------- 评论管理（管理端全量列表与审核） ----------

export interface CommentManageItem {
  id: string
  scenic_id: string
  scenic_name: string
  user_id: string
  username: string
  content: string
  rating: number | null
  audit_status: number
  is_valid: boolean
  ip_address?: string
  created_at: string
}

export interface AllCommentsResult {
  list: CommentManageItem[]
  total: number
}

/** 管理端获取所有评论（RATING，支持内容关键字、分页） */
export function fetchAllComments(params?: {
  keyword?: string
  scenic_id?: string
  page?: number
  page_size?: number
}) {
  return request.get<AllCommentsResult>({
    url: '/api/interaction/all',
    params: params || {}
  })
}

/** 屏蔽评论（逻辑删除） */
export function deleteComment(id: string) {
  return request.delete<null>({
    url: `/api/interaction/comment/${id}`
  })
}

/** 审核通过评论 */
export function approveComment(id: string) {
  return request.post<null>({
    url: `/api/interaction/comment/${id}/approve`
  })
}
