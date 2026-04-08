<template>
  <div class="scenic-detail-page">
    <ElPageHeader
      class="detail-header"
      :title="scenicInfo?.name || '景点详情'"
      @back="goBack"
    >
      <template #content>
        <span class="header-title">{{ scenicInfo?.name || '加载中...' }}</span>
      </template>
    </ElPageHeader>

    <!-- 骨架屏：加载中或名称为空时显示 -->
    <template v-if="loading || !scenicInfo?.name">
      <ElCard shadow="never" class="detail-card">
        <ElSkeleton :rows="6" animated />
      </ElCard>
    </template>

    <template v-else-if="!scenicInfo?.id">
      <ElEmpty description="景点不存在或已下架" class="detail-empty">
        <ElButton type="primary" class="btn-primary-green" @click="goBack">返回列表</ElButton>
      </ElEmpty>
    </template>

    <template v-else>
      <ElCard shadow="never" class="detail-card">
        <!-- Hero：左图右信息 + 点赞/收藏/不感兴趣（is_disliked 时仍完整展示详情） -->
        <ElRow class="detail-hero" :gutter="24">
          <ElCol :xs="24" :md="10">
            <ElImage
              :src="scenicInfo.main_image || defaultImg"
              :preview-src-list="previewList"
              fit="cover"
              class="hero-image"
              preview-teleported
            />
          </ElCol>
          <ElCol :xs="24" :md="14">
            <div class="hero-meta">
              <ElDescriptions :column="1" border size="default" class="desc-block">
                <ElDescriptionsItem label="景点名称">{{ scenicInfo.name || '—' }}</ElDescriptionsItem>
                <ElDescriptionsItem label="景点ID">
                  <span class="desc-id">{{ scenicInfo.id }}</span>
                </ElDescriptionsItem>
                <ElDescriptionsItem label="分类">
                  <ElTag type="success" size="small" effect="plain">{{ getCategoryLabel(scenicInfo.category) }}</ElTag>
                </ElDescriptionsItem>
                <ElDescriptionsItem label="门票价格">
                  <span class="ticket-price">¥{{ Number(scenicInfo.ticket_price ?? 0).toFixed(2) }}</span>
                </ElDescriptionsItem>
                <ElDescriptionsItem label="开放时间">{{ scenicInfo.opening_hours || '-' }}</ElDescriptionsItem>
                <ElDescriptionsItem label="评分与简介">
                  <ElSpace size="large" align="center" class="rate-summary-row">
                    <ElRate
                      :model-value="(scenicInfo as any).rating ?? 0"
                      disabled
                      class="rate-spacer"
                      :max="5"
                    />
                    <span class="summary-text">{{ scenicInfo.summary || '暂无简介' }}</span>
                  </ElSpace>
                </ElDescriptionsItem>
                <ElDescriptionsItem v-if="scenicInfo.address" label="地址">{{ scenicInfo.address }}</ElDescriptionsItem>
              </ElDescriptions>
              <div class="hero-actions">
                <button
                  type="button"
                  class="action-btn like-btn"
                  :class="{ active: scenicInfo.is_liked }"
                  :disabled="interacting"
                  @click="handleInteraction(ActionType.LIKE)"
                >
                  <ElIcon :size="20"><CircleCheckFilled /></ElIcon>
                  <span class="action-num">{{ scenicInfo.like_count ?? 0 }}</span>
                </button>
                <button
                  type="button"
                  class="action-btn collect-btn"
                  :class="{ active: scenicInfo.is_collected }"
                  :disabled="interacting"
                  @click="handleInteraction(ActionType.FAVORITE)"
                >
                  <ElIcon :size="20"><StarFilled /></ElIcon>
                  <span class="action-num">{{ scenicInfo.collect_count ?? 0 }}</span>
                </button>
                <button
                  type="button"
                  class="action-btn dislike-btn"
                  :class="{
                    'is-marked': scenicInfo.is_disliked && !isPendingDislike,
                    'is-pending': isPendingDislike
                  }"
                  :disabled="interacting"
                  @click="handleDislike"
                >
                  <ElIcon :size="20"><CircleClose /></ElIcon>
                  <span class="action-num">{{ dislikeButtonText }}</span>
                </button>
              </div>
            </div>
          </ElCol>
        </ElRow>

        <!-- 详细描述 -->
        <div class="section description-section">
          <h3 class="section-title">详细介绍</h3>
          <div v-if="scenicInfo.description" class="description-body" v-html="scenicInfo.description" />
          <div v-else class="placeholder">该景点暂无详细介绍，欢迎实地探索。</div>
        </div>

        <!-- 相册 -->
        <div v-if="galleryList.length" class="section gallery-section">
          <h3 class="section-title">景点相册</h3>
          <div class="gallery-grid">
            <ElImage
              v-for="(url, idx) in galleryList"
              :key="idx"
              :src="url"
              :preview-src-list="previewList"
              fit="cover"
              class="gallery-item"
              preview-teleported
            />
          </div>
        </div>

        <!-- 评论区 -->
        <div class="section comments-section">
          <h3 class="section-title">评论 ({{ commentList.length }})</h3>
          <div class="comment-input-wrap">
            <ElInput
              v-model="newComment"
              type="textarea"
              :rows="2"
              placeholder="写下你的评价（至少 5 个字）"
              maxlength="500"
              show-word-limit
            />
            <ElButton
              type="primary"
              class="btn-primary-green submit-comment-btn"
              :loading="submittingComment"
              @click="submitComment"
            >
              发表评论
            </ElButton>
          </div>
          <div v-if="commentList.length" class="comment-list">
            <div v-for="item in commentList" :key="item.id" class="comment-item">
              <div class="comment-main">
                <span class="comment-user">{{ item.username || '游客' }}</span>
                <span v-if="item.rating" class="comment-rating">★ {{ item.rating }}</span>
                <p class="comment-content">{{ item.content || '' }}</p>
              </div>
              <div v-if="item.follow_ups?.length" class="comment-replies">
                <div v-for="r in item.follow_ups" :key="r.id" class="reply-item">
                  <span class="comment-user">{{ r.username || '游客' }}</span>
                  <span class="comment-content">{{ r.content || '' }}</span>
                </div>
              </div>
            </div>
          </div>
          <p v-else class="no-comments">暂无评论，快来抢沙发～</p>
        </div>
      </ElCard>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElNotification } from 'element-plus'
import { CircleCheckFilled, StarFilled, CircleClose } from '@element-plus/icons-vue'
import { fetchScenicDetail } from '@/api/scenic'
import type { ScenicDetail } from '@/api/scenic'
import { postInteraction, fetchCommentTree, ActionType } from '@/api/interaction'
import type { CommentItem } from '@/api/interaction'

defineOptions({ name: 'scenic_detail' })

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const scenicInfo = ref<ScenicDetail>({} as ScenicDetail)
const interacting = ref(false)
const commentList = ref<CommentItem[]>([])
const newComment = ref('')
const submittingComment = ref(false)

const dislikeTimer = ref<ReturnType<typeof setTimeout> | null>(null)
const countdownTimer = ref<ReturnType<typeof setInterval> | null>(null)
const countdown = ref(5)
const isPendingDislike = ref(false)
const notificationInstance = ref<{ close: () => void } | null>(null)

/** 默认封面占位图（乡村主题） */
const defaultImg = 'https://placehold.co/320x220/e8f5e9/2d5d3b?text=乡村风景'

const id = computed(() => {
  const p = route.params.id
  return (Array.isArray(p) ? p[0] : p) ?? ''
})

const categoryMap: Record<number, string> = {
  1: '历史古迹',
  2: '户外',
  3: '农家体验',
  4: '自然风光',
  5: '野地',
  6: '民俗文化'
}

function getCategoryLabel(category: number | undefined): string {
  if (category == null) return '—'
  return categoryMap[category] ?? `分类${category}`
}

const galleryList = computed(() => {
  const list = scenicInfo.value?.images
  return Array.isArray(list) ? list.filter(Boolean) : []
})

const previewList = computed(() => {
  const main = scenicInfo.value?.main_image
  const list = galleryList.value
  if (main && !list.includes(main)) return [main, ...list]
  return list.length ? list : (main ? [main] : [])
})

const dislikeButtonText = computed(() => {
  if (isPendingDislike.value) return `撤销自动跳转 (${countdown.value}s)`
  if (scenicInfo.value?.is_disliked) return '已不感兴趣 (点击撤销)'
  return '不感兴趣'
})

function goBack() {
  router.push({ name: 'scenic_list' }).catch(() => {
    router.push('/scenic/list')
  })
}

function clearDislikeTimers() {
  if (dislikeTimer.value) {
    clearTimeout(dislikeTimer.value)
    dislikeTimer.value = null
  }
  if (countdownTimer.value) {
    clearInterval(countdownTimer.value)
    countdownTimer.value = null
  }
  countdown.value = 5
  isPendingDislike.value = false
}

function handleDislike() {
  const sid = id.value
  if (!sid) return
  if (interacting.value) return

  if (scenicInfo.value.is_disliked) {
    interacting.value = true
    postInteraction({ scenic_id: sid, action_type: ActionType.DISLIKE })
      .then((res: { code?: number }) => {
        if (res?.code === 200) {
          scenicInfo.value.is_disliked = false
          ElMessage.success('已撤销屏蔽')
        }
      })
      .catch(() => {})
      .finally(() => {
        interacting.value = false
      })
    return
  }

  if (dislikeTimer.value != null) {
    clearDislikeTimers()
    notificationInstance.value?.close()
    notificationInstance.value = null
    ElMessage.success('已撤销自动跳转')
    return
  }

  isPendingDislike.value = true
  countdown.value = 5
  notificationInstance.value = ElNotification({
    title: '已标记',
    message: '已标记，5秒后自动退出 (点击按钮可撤销)',
    duration: 5000
  } as any)
  countdownTimer.value = setInterval(() => {
    countdown.value = Math.max(0, countdown.value - 1)
    if (countdown.value <= 0 && countdownTimer.value) {
      clearInterval(countdownTimer.value)
      countdownTimer.value = null
    }
  }, 1000)
  dislikeTimer.value = setTimeout(() => {
    clearDislikeTimers()
    notificationInstance.value?.close()
    notificationInstance.value = null
    postInteraction({ scenic_id: sid, action_type: ActionType.DISLIKE })
      .then(() => {
        scenicInfo.value.is_disliked = true
      })
      .catch(() => {})
      .finally(() => {
        router.push('/scenic/list').catch(() => {
          router.push({ name: 'scenic_list' })
        })
      })
  }, 5000)
}

function handleInteraction(type: number) {
  const sid = id.value
  if (!sid) return
  interacting.value = true
  postInteraction({ scenic_id: sid, action_type: type })
    .then((res: { code?: number; data?: { is_valid?: boolean } }) => {
      if (res?.code !== 200 || res?.data == null) return
      const isNowValid = res.data.is_valid ?? true
      if (type === ActionType.LIKE) {
        scenicInfo.value.is_liked = isNowValid
        const delta = isNowValid ? 1 : -1
        scenicInfo.value.like_count = Math.max(0, (scenicInfo.value.like_count ?? 0) + delta)
      } else if (type === ActionType.FAVORITE) {
        scenicInfo.value.is_collected = isNowValid
        const delta = isNowValid ? 1 : -1
        scenicInfo.value.collect_count = Math.max(0, (scenicInfo.value.collect_count ?? 0) + delta)
      }
    })
    .catch(() => {})
    .finally(() => {
      interacting.value = false
    })
}

function loadComments() {
  const sid = id.value
  if (!sid) return
  fetchCommentTree(sid).then((res: { code?: number; data?: CommentItem[] }) => {
    if (res?.code === 200 && Array.isArray(res?.data)) {
      commentList.value = res.data
    }
  }).catch(() => {})
}

function submitComment() {
  const content = newComment.value?.trim() || ''
  if (content.length < 5) {
    ElMessage.warning('评价至少 5 个字符')
    return
  }
  const sid = id.value
  if (!sid) return
  submittingComment.value = true
  postInteraction({ scenic_id: sid, action_type: ActionType.RATING, content })
    .then((res: { code?: number }) => {
      if (res?.code === 200) {
        ElMessage.success('评论成功')
        newComment.value = ''
        loadComments()
        scenicInfo.value.comment_count = (scenicInfo.value.comment_count ?? 0) + 1
      }
    })
    .catch(() => {})
    .finally(() => {
      submittingComment.value = false
    })
}

function loadDetail() {
  const currentId = id.value
  console.log('正在请求详情，ID为:', currentId)

  if (!currentId) {
    loading.value = false
    return
  }

  loading.value = true
  scenicInfo.value = {} as ScenicDetail

  fetchScenicDetail(currentId)
    .then((res: { code?: number; data?: ScenicDetail }) => {
      if (res && res.code === 200 && res.data) {
        scenicInfo.value = res.data
        console.log('✅ 页面数据已就绪:', scenicInfo.value.name)
        loadComments()
      }
    })
    .catch((e) => {
      console.error('详情请求失败:', e)
      ElMessage.error('加载失败')
    })
    .finally(() => {
      loading.value = false
    })
}

onMounted(() => {
  loadDetail()
})
</script>

<style lang="scss" scoped>
.scenic-detail-page {
  padding: 0;
}

.detail-header {
  margin-bottom: 16px;

  :deep(.el-page-header__content) {
    font-size: 18px;
    color: var(--el-text-color-primary);
  }
}

.header-title {
  font-weight: 600;
}

.detail-loading,
.detail-empty {
  padding: 48px 0;
  text-align: center;
  color: var(--el-text-color-secondary);
}

.detail-card {
  border-radius: 8px;
  position: relative;
}

.detail-hero {
  margin-bottom: 24px;

  .hero-image {
    width: 100%;
    max-width: 400px;
    height: 260px;
    border-radius: 8px;
    overflow: hidden;
    display: block;
  }

  .hero-meta {
    height: 100%;
  }

  .hero-actions {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-top: 16px;
    flex-wrap: wrap;
  }

  .action-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 8px 14px;
    border: 1px solid var(--el-border-color);
    border-radius: 8px;
    background: var(--el-fill-color-blank);
    color: var(--el-text-color-secondary);
    font-size: 14px;
    cursor: pointer;
    transition: transform 0.2s ease, color 0.2s, border-color 0.2s;

    &:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }

    .action-num {
      color: var(--el-text-color-secondary);
      font-variant-numeric: tabular-nums;
    }
  }

  .like-btn {
    &:not(:disabled):hover,
    &.active {
      color: #f56c6c;
      border-color: #f56c6c;

      .action-num {
        color: #f56c6c;
      }
    }
    &.active:not(:disabled) {
      transform: scale(1.05);
    }
  }

  .collect-btn {
    &:not(:disabled):hover,
    &.active {
      color: #e6a23c;
      border-color: #e6a23c;

      .action-num {
        color: #e6a23c;
      }
    }
  }

  .dislike-btn {
    color: var(--el-text-color-secondary);
    transition: color 0.2s, border-color 0.2s, background 0.2s;

    .action-num {
      color: inherit;
    }

    &.is-marked {
      color: #303133;
      border-color: #606266;
      background: var(--el-fill-color-light);

      .action-num {
        color: #303133;
      }
    }

    &.is-pending {
      color: #e6a23c;
      border-color: #e6a23c;
      background: rgba(230, 162, 60, 0.12);

      .action-num {
        color: #e6a23c;
      }
    }
  }
}

.desc-block {
  :deep(.el-descriptions__label) {
    width: 100px;
    color: var(--el-text-color-secondary);
  }
}

.rate-summary-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}

.rate-spacer {
  margin-right: 20px;
  flex-shrink: 0;
}

.summary-text {
  max-width: 480px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
}

.desc-id {
  font-family: var(--el-font-family-mono);
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

.desc-summary {
  color: var(--el-text-color-regular);
  line-height: 1.5;
}

.ticket-price {
  color: #d97706;
  font-weight: 600;
}

.section {
  margin-bottom: 24px;

  &:last-child {
    margin-bottom: 0;
  }
}

.section-title {
  font-size: 16px;
  color: var(--el-text-color-primary);
  margin: 0 0 12px 0;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.summary-text {
  margin: 0;
  color: var(--el-text-color-regular);
  line-height: 1.6;
}

.description-body {
  color: var(--el-text-color-regular);
  line-height: 1.8;
  word-break: break-word;

  :deep(img) {
    max-width: 100%;
    height: auto;
    border-radius: 4px;
  }

  :deep(p) {
    margin: 0 0 0.75em 0;
  }
}

.placeholder {
  color: var(--el-text-color-secondary);
  margin: 0;
  padding: 24px 0;
  text-align: center;
  font-style: italic;
}

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
}

.gallery-item {
  width: 100%;
  aspect-ratio: 4/3;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
}

/* 评论区 */
.comment-input-wrap {
  margin-bottom: 20px;

  .el-input {
    margin-bottom: 10px;
  }
}

.submit-comment-btn {
  margin-top: 8px;
}

.comment-list {
  margin-top: 16px;
}

.comment-item {
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);

  &:last-child {
    border-bottom: none;
  }
}

.comment-main {
  .comment-user {
    font-weight: 500;
    color: var(--el-text-color-primary);
    margin-right: 8px;
  }
  .comment-rating {
    color: #e6a23c;
    font-size: 13px;
  }
  .comment-content {
    margin: 6px 0 0 0;
    color: var(--el-text-color-regular);
    line-height: 1.5;
    font-size: 14px;
  }
}

.comment-replies {
  margin-top: 10px;
  padding-left: 20px;
  border-left: 2px solid var(--el-border-color-lighter);
}

.reply-item {
  padding: 6px 0;
  font-size: 13px;

  .comment-user {
    margin-right: 6px;
  }
  .comment-content {
    margin: 0;
  }
}

.no-comments {
  color: var(--el-text-color-secondary);
  margin: 16px 0 0 0;
  font-size: 14px;
}

/* 乡村绿主题 */
.btn-primary-green {
  --el-button-bg-color: #2d5d3b;
  --el-button-border-color: #2d5d3b;
  --el-button-hover-bg-color: #3d7d4b;
  --el-button-hover-border-color: #3d7d4b;
}
</style>
