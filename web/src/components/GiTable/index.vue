<template>
  <div class="gi-table">
    <div class="gi-table__toolbar">
      <span class="gi-table__title">{{ title }}</span>
      <a-button type="text" size="small" @click="emit('refresh')">
        <template #icon>
          <icon-refresh />
        </template>
      </a-button>
    </div>
    <a-table
      :row-key="rowKey"
      :columns="columns"
      :data="data"
      :loading="loading"
      :pagination="pagination"
      :bordered="false"
      @page-change="onPageChange"
      @page-size-change="onPageSizeChange"
    >
      <template v-if="$slots.status" #status="{ record }">
        <slot name="status" :record="record" />
      </template>
      <template v-if="$slots.gender" #gender="{ record }">
        <slot name="gender" :record="record" />
      </template>
      <template v-if="$slots.isShow" #isShow="{ record }">
        <slot name="isShow" :record="record" />
      </template>
      <template v-if="$slots.action" #action="{ record }">
        <slot name="action" :record="record" />
      </template>
    </a-table>
  </div>
</template>

<script setup lang="ts">
import type { TableColumnData, TableData } from '@arco-design/web-vue'

const props = defineProps<{
  title: string
  rowKey: string
  columns: TableColumnData[]
  data: TableData[]
  loading?: boolean
  pagination?: boolean | object
}>()

const emit = defineEmits<{
  refresh: []
  pageChange: [page: number]
  pageSizeChange: [size: number]
}>()

function isPaginationObject(p: unknown): p is { current: number; pageSize: number } {
  return typeof p === 'object' && p !== null && 'current' in p && 'pageSize' in p
}

function onPageChange(page: number) {
  if (isPaginationObject(props.pagination)) {
    props.pagination.current = page
  }
  emit('pageChange', page)
}

function onPageSizeChange(size: number) {
  if (isPaginationObject(props.pagination)) {
    props.pagination.pageSize = size
    props.pagination.current = 1
  }
  emit('pageSizeChange', size)
}
</script>

<style scoped lang="scss">
.gi-table {
  background: var(--color-bg-2);
  border-radius: 8px;
  padding: 16px;
}

.gi-table__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.gi-table__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-1);
}
</style>
