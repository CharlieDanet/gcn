<template>
  <div class="console">
    <!-- 欢迎横幅 + 实时时间 -->
    <WelcomeBanner />

    <!-- 顶部四个统计卡片（未读通知、全部通知、今日登录、今日操作） -->
    <DataStatistics />

    <!-- 分类导航 + 景点列表（分类 -> 景点 查询联动） -->
    <ElCard class="category-scenic-card" shadow="hover">
      <template #header>
        <span class="card-title">按分类浏览</span>
      </template>
      <div class="category-nav-wrap">
        <ElRadioGroup v-model="selectedCategoryId" size="default" class="category-radio-group" @change="loadScenicList">
          <ElRadioButton value="">全部</ElRadioButton>
          <ElRadioButton v-for="item in categoryList" :key="item.id" :value="item.id">
            {{ item.name }}
          </ElRadioButton>
        </ElRadioGroup>
      </div>
      <div class="scenic-list-wrap">
        <ElScrollbar v-if="scenicList.length" height="280px" class="scenic-scrollbar">
          <ul class="scenic-card-list">
            <li
              v-for="(row, index) in scenicList"
              :key="row.id"
              class="scenic-card-item"
              @click="goScenicDetail(row.id)"
            >
              <div class="scenic-card-thumb">
                <img v-if="row.main_image" :src="row.main_image" :alt="row.name" loading="lazy" />
                <span v-else class="scenic-card-placeholder">景</span>
              </div>
              <div class="scenic-card-info">
                <div class="scenic-card-name">{{ row.name || '-' }}</div>
                <div v-if="row.summary" class="scenic-card-summary">{{ row.summary.slice(0, 24) }}{{ row.summary.length > 24 ? '…' : '' }}</div>
              </div>
            </li>
          </ul>
        </ElScrollbar>
        <div v-else class="empty-tip">暂无景点数据</div>
      </div>
    </ElCard>

    <!-- 推荐区域：两行四卡 -->
    <ElRow :gutter="20" class="recommend-section">
      <!-- 第一行：猜你喜欢(16) + 热门 Top10(8) -->
      <ElCol :xs="24" :lg="16">
        <ElCard class="recommend-card card-ai" shadow="hover">
          <template #header>
            <span class="card-title">猜你喜欢 (AI 智能推荐)</span>
          </template>
          <div class="card-body card-body-ai">
            <ElScrollbar v-if="aiList.length" height="400px" class="ai-scrollbar">
              <TransitionGroup name="ai-list" tag="ul" class="ai-list">
                <li
                  v-for="(row, index) in aiList"
                  :key="row.data?.id ?? index"
                  class="ai-item"
                  :style="{ '--stagger': index }"
                >
                  <div class="ai-item-thumb">
                    <img
                      v-if="row.data?.main_image"
                      :src="row.data.main_image"
                      :alt="row.data?.name"
                      loading="lazy"
                    />
                    <span v-else class="ai-item-thumb-placeholder">景</span>
                  </div>
                  <div class="ai-item-main">
                    <div class="ai-item-title">{{ row.data?.name || '-' }}</div>
                    <div v-if="row.data?.category != null" class="ai-item-category">
                      {{ row.data.category }}
                    </div>
                  </div>
                  <div v-if="row.reason" class="ai-item-reason">
                    {{ row.reason }}
                  </div>
                </li>
              </TransitionGroup>
            </ElScrollbar>
            <div v-else class="empty-tip">暂无个性化推荐，登录后或完善行为数据后可获得</div>
          </div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :lg="8">
        <ElCard class="recommend-card card-hot" shadow="hover">
          <template #header>
            <span class="card-title">热门景点 Top 10</span>
          </template>
          <div class="card-body">
            <ElTable v-if="hotList.length" :data="hotList" stripe style="width: 100%">
              <ElTableColumn label="排名" width="72" align="center">
                <template #default="{ $index }">
                  <span :class="['rank-num', rankClass($index)]">{{ $index + 1 }}</span>
                </template>
              </ElTableColumn>
              <ElTableColumn label="景点" prop="data.name" min-width="120">
                <template #default="{ row }">
                  <span class="spot-name">{{ row.data?.name || '-' }}</span>
                </template>
              </ElTableColumn>
            </ElTable>
            <div v-else class="empty-tip">暂无数据</div>
          </div>
        </ElCard>
      </ElCol>

      <!-- 第二行：最受收藏(12) + 宝藏冷门(12) -->
      <ElCol :xs="24" :lg="12">
        <ElCard class="recommend-card card-fav" shadow="hover">
          <template #header>
            <span class="card-title">最受游客收藏</span>
          </template>
          <div class="card-body">
            <ElTable v-if="favList.length" :data="favList" stripe style="width: 100%">
              <ElTableColumn label="排名" width="72" align="center">
                <template #default="{ $index }">
                  <span :class="['rank-num', rankClass($index)]">{{ $index + 1 }}</span>
                </template>
              </ElTableColumn>
              <ElTableColumn label="景点" min-width="140">
                <template #default="{ row }">
                  <span class="spot-name">{{ row.data?.name || '-' }}</span>
                </template>
              </ElTableColumn>
            </ElTable>
            <div v-else class="empty-tip">暂无数据</div>
          </div>
        </ElCard>
      </ElCol>
      <ElCol :xs="24" :lg="12">
        <ElCard class="recommend-card card-niche" shadow="hover">
          <template #header>
            <span class="card-title">宝藏冷门发现</span>
          </template>
          <div class="card-body">
            <ElTable v-if="nicheList.length" :data="nicheList" stripe style="width: 100%">
              <ElTableColumn label="排名" width="72" align="center">
                <template #default="{ $index }">
                  <span :class="['rank-num', rankClass($index)]">{{ $index + 1 }}</span>
                </template>
              </ElTableColumn>
              <ElTableColumn label="景点" min-width="140">
                <template #default="{ row }">
                  <span class="spot-name">{{ row.data?.name || '-' }}</span>
                </template>
              </ElTableColumn>
            </ElTable>
            <div v-else class="empty-tip">暂无数据</div>
          </div>
        </ElCard>
      </ElCol>
    </ElRow>
  </div>
</template>

<script setup lang="ts">
  import { ref, onMounted } from 'vue'
  import { useRouter } from 'vue-router'
  import WelcomeBanner from './widget/WelcomeBanner.vue'
  import DataStatistics from './widget/DataStatistics.vue'
  import { useCommon } from '@/composables/useCommon'
  import { useUserStore } from '@/store/modules/user'
  import { fetchRecommendHome, isRecommendSuccess } from '@/api/recommend'
  import type { RecommendScenicItem } from '@/api/recommend'
  import { fetchScenicCategories, fetchScenicList } from '@/api/scenic'
  import type { ScenicListItem } from '@/api/scenic'
  import type { ScenicCategoryItem } from '@/api/scenic'

  defineOptions({ name: 'Console' })

  useCommon().scrollToTop()

  const router = useRouter()
  const userStore = useUserStore()

  const aiList = ref<RecommendScenicItem[]>([])
  const hotList = ref<RecommendScenicItem[]>([])
  const favList = ref<RecommendScenicItem[]>([])
  const nicheList = ref<RecommendScenicItem[]>([])

  const categoryList = ref<{ id: string; name: string }[]>([])
  const selectedCategoryId = ref<string>('')
  const scenicList = ref<ScenicListItem[]>([])

  const indexFrom1 = (index: number) => index + 1

  const rankClass = (index: number) => {
    if (index === 0) return 'rank-num rank-badge-1'
    if (index === 1) return 'rank-num rank-badge-2'
    if (index === 2) return 'rank-num rank-badge-3'
    return 'rank-num'
  }

  const loadRecommend = async () => {
    const userId = userStore.info?.id ?? ''
    if (!userId) {
      return
    }
    try {
      const res = await fetchRecommendHome(userId)
      if (isRecommendSuccess(res)) {
        aiList.value = res.data.ai_personal || []
        hotList.value = res.data.popular_rank || []
        favList.value = res.data.most_favorited || []
        nicheList.value = res.data.hidden_gems || []
      }
    } catch (e) {
      console.error('首页推荐加载失败:', e)
    }
  }

  const loadCategories = () => {
    fetchScenicCategories()
      .then((res: any) => {
        const data = res?.data
        categoryList.value = Array.isArray(data)
          ? data.map((c: ScenicCategoryItem) => ({ id: c.id, name: c.name || '' }))
          : []
      })
      .catch(() => {
        categoryList.value = []
      })
  }

  const loadScenicList = () => {
    fetchScenicList({
      category_config_id: selectedCategoryId.value || undefined
    })
      .then((res: any) => {
        const data = res?.data
        scenicList.value = Array.isArray(data) ? data : []
      })
      .catch(() => {
        scenicList.value = []
      })
  }

  const goScenicDetail = (id: string) => {
    router.push({ name: 'scenic_detail', params: { id } })
  }

  onMounted(() => {
    loadRecommend()
    loadCategories()
    loadScenicList()
  })
</script>

<style lang="scss" scoped>
  @use './style';

  /* 分类导航 + 景点列表（乡村绿主题） */
  .category-scenic-card {
    margin-bottom: 20px;
    border-radius: 12px;
    overflow: hidden;

    :deep(.el-card__header) {
      padding: 14px 20px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }
  }

  .category-nav-wrap {
    margin-bottom: 16px;
  }

  .category-radio-group {
    :deep(.el-radio-button__inner) {
      border-color: #2d5d3b;
      color: #2d5d3b;
    }
    :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
      background-color: #2d5d3b;
      border-color: #2d5d3b;
      box-shadow: -1px 0 0 0 #2d5d3b;
    }
    :deep(.el-radio-button:first-child .el-radio-button__inner) {
      border-left-color: #2d5d3b;
    }
  }

  .scenic-list-wrap {
    min-height: 120px;
  }

  .scenic-scrollbar {
    padding: 0 4px;
  }

  .scenic-card-list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
    gap: 12px;
  }

  .scenic-card-item {
    cursor: pointer;
    border-radius: 10px;
    overflow: hidden;
    background: linear-gradient(to bottom, #f9fbf9, #fff);
    border: 1px solid rgba(45, 93, 59, 0.15);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }

  .scenic-card-item:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(45, 93, 59, 0.15);
  }

  .scenic-card-thumb {
    width: 100%;
    aspect-ratio: 4/3;
    overflow: hidden;
    background: rgba(45, 93, 59, 0.08);
  }

  .scenic-card-thumb img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }

  .scenic-card-placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    height: 100%;
    font-size: 24px;
    font-weight: 600;
    color: #2d5d3b;
  }

  .scenic-card-info {
    padding: 10px 12px;
  }

  .scenic-card-name {
    font-weight: 600;
    font-size: 14px;
    color: var(--el-text-color-primary);
    margin-bottom: 4px;
  }

  .scenic-card-summary {
    font-size: 12px;
    color: var(--el-text-color-secondary);
    line-height: 1.35;
  }

  .recommend-section {
    margin-top: 0;
  }

  .recommend-card {
    margin-bottom: 20px;
    border-radius: 12px;
    overflow: hidden;

    :deep(.el-card__header) {
      padding: 14px 20px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    .card-title {
      font-size: 15px;
    }

    .card-body {
      height: 450px;
      overflow-y: auto;
      padding: 0 4px;
    }

    /* 猜你喜欢：固定高度 + 自定义列表 */
    .card-body-ai {
      height: auto;
      min-height: 400px;
      padding: 0;
    }

    .ai-scrollbar {
      padding: 0 8px;
    }

    .ai-list {
      list-style: none;
      margin: 0;
      padding: 0;
    }

    .ai-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 12px 14px;
      margin-bottom: 8px;
      border-radius: 10px;
      background: linear-gradient(to right, #f9fbf9, #ffffff);
      border: 1px solid transparent;
      transition: transform 0.25s ease, box-shadow 0.25s ease;
    }

    .ai-item:hover {
      transform: scale(1.02);
      box-shadow: 0 6px 20px rgba(45, 93, 59, 0.12);
    }

    .ai-item-thumb {
      flex-shrink: 0;
      width: 56px;
      height: 56px;
      border-radius: 8px;
      overflow: hidden;
      background: var(--el-fill-color-light);
    }

    .ai-item-thumb img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .ai-item-thumb-placeholder {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      height: 100%;
      font-size: 20px;
      font-weight: 600;
      color: #2d5d3b;
      background: rgba(45, 93, 59, 0.08);
    }

    .ai-item-main {
      flex: 1;
      min-width: 0;
    }

    .ai-item-title {
      font-weight: 600;
      font-size: 14px;
      color: var(--el-text-color-primary);
      margin-bottom: 2px;
    }

    .ai-item-category {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }

    .ai-item-reason {
      flex-shrink: 0;
      max-width: 42%;
      padding: 6px 10px;
      font-size: 12px;
      line-height: 1.4;
      border-radius: 6px;
      background: rgba(45, 93, 59, 0.1);
      color: #2d5d3b;
      border: 1px solid #2d5d3b;
      animation: reason-glow 2.5s ease-in-out infinite;
    }

    @keyframes reason-glow {
      0%,
      100% {
        box-shadow: 0 0 0 0 rgba(45, 93, 59, 0.2);
      }
      50% {
        box-shadow: 0 0 10px 2px rgba(45, 93, 59, 0.35);
      }
    }

    /* 猜你喜欢列表进入动画（逐个浮现） */
    .ai-list-enter-active {
      transition: opacity 0.4s ease, transform 0.4s ease;
      transition-delay: calc(var(--stagger, 0) * 55ms);
    }

    .ai-list-enter-from {
      opacity: 0;
      transform: translateY(12px);
    }

    .ai-list-enter-to {
      opacity: 1;
      transform: translateY(0);
    }

    .ai-list-move {
      transition: transform 0.35s ease;
    }

    /* 列表项：乡村田园渐变背景 */
    :deep(.el-table__body tr) {
      background: linear-gradient(to right, #f9fbf9, #ffffff);
    }

    :deep(.el-table__body tr.el-table__row--striped) {
      background: linear-gradient(to right, #f0f4f0, #f9fbf9);
    }

    .spot-name {
      font-weight: 600;
      margin-right: 8px;
      border-left: 4px solid #2d5d3b;
      padding-left: 8px;
    }

    /* AI 理由 tag：呼吸闪烁动效 */
    .reason-tag {
      vertical-align: middle;
      animation: reason-breathe 2.5s ease-in-out infinite;
    }

    @keyframes reason-breathe {
      0%,
      100% {
        opacity: 1;
        box-shadow: 0 0 0 0 rgba(45, 93, 59, 0.2);
      }
      50% {
        opacity: 0.92;
        box-shadow: 0 0 10px 2px rgba(45, 93, 59, 0.35);
      }
    }

    .empty-tip {
      padding: 40px 20px;
      text-align: center;
      color: var(--el-text-color-secondary);
      font-size: 14px;
    }

    .rank-num {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      font-weight: 700;
      font-size: 13px;
      background: var(--el-fill-color-light);
      color: var(--el-text-color-regular);
    }

    .rank-badge-1 {
      background-color: #ffd700;
      color: #fff;
      border-radius: 50%;
      width: 24px;
      height: 24px;
      text-align: center;
    }

    .rank-badge-2 {
      background-color: #c0c0c0;
      color: #fff;
      border-radius: 50%;
      width: 24px;
      height: 24px;
      text-align: center;
    }

    .rank-badge-3 {
      background-color: #cd7f32;
      color: #fff;
      border-radius: 50%;
      width: 24px;
      height: 24px;
      text-align: center;
    }
  }
</style>
