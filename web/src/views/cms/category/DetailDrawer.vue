<template>
  <a-drawer
    v-model:visible="visible"
    :header="false"
    :footer="false"
    :width="isMobile ? '100%' : 480"
    :height="isMobile ? 'min(88vh, 100%)' : undefined"
    :placement="isMobile ? 'bottom' : 'right'"
    :drawer-style="drawerShellStyle"
    unmount-on-close
    :class="['category-detail-drawer', { 'category-detail-drawer--mobile': isMobile }]"
    @cancel="visible = false"
  >
    <div v-if="record" class="detail-root">
      <!-- 玻璃质感顶栏：PC 显示标题；移动端仅居中 Handle -->
      <header class="glass-header" :class="{ 'glass-header--mobile': isMobile }">
        <div v-if="isMobile" class="handle-bar" aria-hidden="true" />
        <template v-else>
          <h2 class="glass-title">分类详情</h2>
          <p class="glass-subtitle">{{ record.name }}</p>
        </template>
      </header>

      <div class="detail-body">
        <a-descriptions
          :column="descColumn"
          bordered
          :size="isMobile ? 'medium' : 'large'"
          class="apple-descriptions"
        >
          <a-descriptions-item label="分类名称">
            {{ record.name }}
          </a-descriptions-item>
          <a-descriptions-item label="分类 ID">
            <span class="mono">{{ record.id }}</span>
          </a-descriptions-item>
          <a-descriptions-item label="图标">
            {{ record.icon || '—' }}
          </a-descriptions-item>
          <a-descriptions-item label="排序值">
            {{ Number(record.sort) }}
          </a-descriptions-item>
          <a-descriptions-item label="是否显示">
            <GiCellTag :is-show="normalizeIsShow(record.is_show)" />
          </a-descriptions-item>
          <a-descriptions-item label="创建时间">
            {{ record.created_at || '—' }}
          </a-descriptions-item>
        </a-descriptions>
      </div>
    </div>
    <a-empty v-else description="暂无数据" />
  </a-drawer>
</template>

<script setup lang="ts">
import { computed, type CSSProperties } from 'vue'
import { useBreakpoints, breakpointsAntDesign } from '@vueuse/core'
import { normalizeIsShow, type CmsCategoryItem } from '@/apis/cms/category'
import GiCellTag from '@/components/GiCellTag/index.vue'

defineOptions({ name: 'CategoryDetailDrawer' })

const visible = defineModel<boolean>('visible', { required: true })

const props = defineProps<{
  record: CmsCategoryItem | null
}>()

const breakpoints = useBreakpoints(breakpointsAntDesign)
const isMobile = breakpoints.smaller('md')

/** 移动端强制单列；桌面端双列更接近 Apple「设置」式信息密度 */
const descColumn = computed(() => (isMobile.value ? 1 : 2))

const drawerShellStyle = computed<CSSProperties>(() =>
  isMobile.value
    ? {
        borderRadius: '16px 16px 0 0',
        paddingBottom: 'max(12px, env(safe-area-inset-bottom, 0px))'
      }
    : {}
)
</script>

<style scoped lang="scss">
.detail-root {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

/* 玻璃顶栏：浅色雾面 + 轻边框，偏 Apple 设置/小组件质感 */
.glass-header {
  margin: -8px -20px 20px;
  padding: 18px 20px 16px;
  background: color-mix(in srgb, var(--color-bg-2) 72%, transparent);
  backdrop-filter: blur(24px) saturate(1.6);
  -webkit-backdrop-filter: blur(24px) saturate(1.6);
  border-bottom: 1px solid color-mix(in srgb, var(--color-border-2) 55%, transparent);
  box-shadow: 0 1px 0 color-mix(in srgb, var(--color-bg-1) 40%, transparent);

  &.glass-header--mobile {
    display: flex;
    align-items: center;
    justify-content: center;
    margin: -12px -16px 16px;
    padding: 10px 16px 14px;
    border-radius: 16px 16px 0 0;
  }
}

.handle-bar {
  width: 40px;
  height: 5px;
  border-radius: 100px;
  background: color-mix(in srgb, var(--color-text-1) 16%, transparent);
}

.glass-title {
  margin: 0 0 4px;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
  color: var(--color-text-1);
}

.glass-subtitle {
  margin: 0;
  font-size: 14px;
  color: var(--color-text-3);
}

.detail-body {
  flex: 1;
  min-height: 0;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace;
  font-size: 12px;
  word-break: break-all;
  color: var(--color-text-2);
}

.apple-descriptions {
  :deep(.arco-descriptions-item-label) {
    font-weight: 500;
    color: var(--color-text-2);
  }

  :deep(.arco-descriptions-item-value) {
    color: var(--color-text-1);
  }
}
</style>

<!-- 抽屉常挂载到 body，补充圆角与安全区 -->
<style lang="scss">
.category-detail-drawer--mobile.arco-drawer {
  .arco-drawer-mask {
    border-radius: 0;
  }
}
</style>
