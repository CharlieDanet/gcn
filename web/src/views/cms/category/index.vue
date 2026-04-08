<template>
  <div class="app-container" :class="{ 'is-mobile': isMobile }">
    <div class="table-toolbar">
      <div class="toolbar-left">
        <a-space wrap :size="8">
          <a-input
            v-model="queryForm.name"
            placeholder="分类名称"
            allow-clear
            :style="{ width: isMobile ? '100%' : '200px' }"
          />
          <a-button type="primary" @click="search">
            <template #icon>
              <icon-search />
            </template>
            查询
          </a-button>
          <a-button @click="reset">
            <template #icon>
              <icon-refresh />
            </template>
            重置
          </a-button>
          <a-button type="outline" @click="handleAdd">
            <template #icon>
              <icon-plus />
            </template>
            新增分类
          </a-button>
        </a-space>
      </div>
    </div>

    <transition name="view-fade" mode="out-in">
      <div v-if="!isMobile" key="desktop" class="table-view">
        <GiTable
          title="分类管理"
          row-key="id"
          :columns="columns"
          :data="categoryList"
          :loading="loading"
          :pagination="pagination"
          @refresh="search"
          @page-change="search"
          @page-size-change="search"
        >
          <template #isShow="{ record }">
            <GiCellTag :is-show="normalizeIsShow(record.is_show)" />
          </template>
          <template #action="{ record }">
            <a-space>
              <a-button type="text" size="mini" @click="openDetail(record)">详情</a-button>
              <a-button type="text" size="mini" @click="handleEdit(record)">修改</a-button>
              <a-popconfirm content="确定删除？" @ok="() => onDelete(record)">
                <a-button type="text" status="danger" size="mini">删除</a-button>
              </a-popconfirm>
            </a-space>
          </template>
        </GiTable>
      </div>

      <div v-else key="mobile" class="mobile-view">
        <a-spin :loading="loading" style="width: 100%">
          <div
            v-for="item in categoryList"
            :key="item.id"
            class="jz-card-item"
          >
            <div
              class="jz-card-inner"
              role="button"
              tabindex="0"
              @click="onMobileCardClick(item)"
              @touchstart.passive="onTouchStart(item)"
              @touchend="onTouchEnd"
              @touchcancel="onTouchEnd"
            >
              <div class="jz-card-header">
                <span class="jz-card-name">{{ item.name }}</span>
                <div class="jz-card-header-right" @click.stop>
                  <GiCellTag :is-show="normalizeIsShow(item.is_show)" />
                  <a-popconfirm content="确定删除？" @ok="() => onDelete(item)">
                    <a-button type="text" status="danger" size="mini" class="card-del-btn">
                      <template #icon>
                        <icon-delete />
                      </template>
                    </a-button>
                  </a-popconfirm>
                </div>
              </div>
              <div class="jz-card-meta">排序值：{{ Number(item.sort) }}</div>
              <div class="jz-card-actions" @click.stop>
                <a-button type="text" size="small" @click="openDetail(item)">查看详情</a-button>
              </div>
            </div>
          </div>
          <div class="pagination-wrapper">
            <a-pagination
              v-bind="pagination"
              size="small"
              simple
              @change="pagination.onChange"
            />
          </div>
        </a-spin>
      </div>
    </transition>

    <AddModal v-model:visible="modalVisible" :edit-record="editRecord" @success="search" />
    <DetailDrawer v-model:visible="detailVisible" :record="detailRecord" />
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useBreakpoints, breakpointsAntDesign } from '@vueuse/core'
import type { TableColumnData } from '@arco-design/web-vue'
import { Message, Modal } from '@arco-design/web-vue'
import { deleteCategory, listCategories, normalizeIsShow, type CmsCategoryItem } from '@/apis/cms/category'
import { useTable } from '@/hooks'
import GiTable from '@/components/GiTable/index.vue'
import GiCellTag from '@/components/GiCellTag/index.vue'
import AddModal from './AddModal.vue'
import DetailDrawer from './DetailDrawer.vue'

defineOptions({ name: 'CmsCategoryManagement' })

const breakpoints = useBreakpoints(breakpointsAntDesign)
const isMobile = breakpoints.smaller('md')

const queryForm = reactive({
  name: ''
})

const {
  loading,
  tableData: categoryList,
  pagination,
  search,
  handleDelete
} = useTable<CmsCategoryItem>(
  async ({ page, size }) => {
    const all = await listCategories()
    const q = queryForm.name.trim().toLowerCase()
    const filtered = q ? all.filter((r) => String(r.name).toLowerCase().includes(q)) : all
    const total = filtered.length
    const start = (page - 1) * size
    return { list: filtered.slice(start, start + size), total }
  },
  { immediate: true, remove: deleteCategory }
)

function reset() {
  queryForm.name = ''
  pagination.current = 1
  void search()
}

async function onDelete(record: CmsCategoryItem) {
  try {
    await handleDelete(record)
  } catch {
    Message.error('删除失败')
  }
}

const columns: TableColumnData[] = [
  { title: '分类名称', dataIndex: 'name', minWidth: 160 },
  { title: '图标', dataIndex: 'icon', width: 140, ellipsis: true, tooltip: true },
  { title: '排序', dataIndex: 'sort', width: 88 },
  { title: '显示', slotName: 'isShow', width: 100 },
  { title: '创建时间', dataIndex: 'created_at', width: 170 },
  { title: '操作', slotName: 'action', width: 220, fixed: 'right' }
]

const modalVisible = ref(false)
const editRecord = ref<CmsCategoryItem | null>(null)

const detailVisible = ref(false)
const detailRecord = ref<CmsCategoryItem | null>(null)

function openDetail(row: CmsCategoryItem) {
  detailRecord.value = row
  detailVisible.value = true
}

function handleAdd() {
  editRecord.value = null
  modalVisible.value = true
}

function handleEdit(row: CmsCategoryItem) {
  editRecord.value = row
  modalVisible.value = true
}

/** 移动端：短按进入修改；长按弹出删除确认 */
let pressTimer: ReturnType<typeof setTimeout> | null = null
let suppressNextTap = false

function onTouchStart(item: CmsCategoryItem) {
  suppressNextTap = false
  pressTimer = window.setTimeout(() => {
    pressTimer = null
    suppressNextTap = true
    Modal.confirm({
      title: '确认删除',
      content: `确定删除分类「${item.name}」？`,
      onOk: async () => {
        await onDelete(item)
      }
    })
  }, 650)
}

function onTouchEnd() {
  if (pressTimer != null) {
    clearTimeout(pressTimer)
    pressTimer = null
  }
}

function onMobileCardClick(item: CmsCategoryItem) {
  if (suppressNextTap) {
    suppressNextTap = false
    return
  }
  handleEdit(item)
}
</script>

<style scoped lang="scss">
.app-container {
  min-height: 100%;
  padding: 20px;
  background-color: var(--color-bg-1);

  &.is-mobile {
    :deep(.arco-space-item) {
      width: 100%;
    }
  }
}

.table-toolbar {
  margin-bottom: 16px;
}

.view-fade-enter-active,
.view-fade-leave-active {
  transition: opacity 0.3s ease;
}

.view-fade-enter-from,
.view-fade-leave-to {
  opacity: 0;
}

.jz-card-item {
  margin-bottom: 12px;
}

.jz-card-inner {
  padding: 16px;
  cursor: pointer;
  background: var(--color-bg-2);
  border: 1px solid var(--color-border-1);
  border-radius: 16px;
  transition: all 0.2s;

  &:active {
    background: var(--color-fill-2);
    transform: scale(0.98);
  }
}

.jz-card-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.jz-card-name {
  flex: 1;
  font-size: 18px;
  font-weight: 600;
  line-height: 1.3;
  color: var(--color-text-1);
  word-break: break-word;
}

.jz-card-header-right {
  display: flex;
  flex-shrink: 0;
  gap: 4px;
  align-items: center;
}

.card-del-btn {
  padding: 0 4px;
}

.jz-card-meta {
  margin-top: 12px;
  font-size: 13px;
  color: var(--color-text-3);
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 8px;
}

.jz-card-actions {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid var(--color-border-2);
}

</style>
