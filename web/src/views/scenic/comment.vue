<template>
  <div class="comment-page">
    <ElCard shadow="never" class="comment-card">
      <template #header>
        <div class="card-header">
          <span>评论互动管理</span>
        </div>
      </template>

      <div class="search-area">
        <ElForm :model="searchForm" inline class="search-form">
          <ElFormItem label="内容关键字">
            <ElInput
              v-model="searchKeyword"
              placeholder="按评论内容模糊搜索"
              clearable
              style="width: 220px"
              @keyup.enter="handleSearch"
            />
          </ElFormItem>
          <ElFormItem>
            <ElButton type="primary" class="btn-primary-green" @click="handleSearch">搜索</ElButton>
            <ElButton @click="handleReset">重置</ElButton>
          </ElFormItem>
        </ElForm>
      </div>

      <ElTable
        v-loading="loading"
        :data="list"
        stripe
        row-key="id"
        class="comment-table"
        :row-class-name="tableRowClassName"
        table-layout="fixed"
      >
        <ElTableColumn prop="scenic_name" label="景点名称" min-width="150" show-overflow-tooltip />
        <ElTableColumn prop="username" label="发布用户" width="120" />
        <ElTableColumn label="评论内容" min-width="250" show-overflow-tooltip>
          <template #default="{ row }">
            <span
              :class="['content-preview', { 'content-shielded': !row.is_valid }]"
              @click="openContentDialog(row)"
            >
              {{ row.content || '—' }}
            </span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="星级" width="160" align="center">
          <template #default="{ row }">
            <div class="rate-cell">
              <ElRate
                :model-value="row.rating ?? 0"
                disabled
                show-score
                text-color="#e6a23c"
                :max="5"
                score-template="{value} 星"
              />
            </div>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="ip_address" label="IP地址" width="140" show-overflow-tooltip />
        <ElTableColumn label="状态" width="100">
          <template #default="{ row }">
            <ElTag v-if="row.is_valid === false" type="info">已屏蔽</ElTag>
            <ElTag v-else-if="row.audit_status === 1" type="success">已通过</ElTag>
            <ElTag v-else type="warning">待审核</ElTag>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="created_at" label="发布时间" width="180" />
        <ElTableColumn label="审核" width="150" fixed="right" align="center">
          <template #default="{ row }">
            <template v-if="row.is_valid">
              <ElButton
                v-if="row.audit_status === 0"
                type="success"
                link
                class="btn-link-green"
                @click="handleApprove(row)"
              >
                通过
              </ElButton>
              <ElButton type="danger" link @click="handleShield(row)">屏蔽</ElButton>
            </template>
            <span v-else class="text-muted">—</span>
          </template>
        </ElTableColumn>
      </ElTable>

      <div class="pagination-wrap">
        <ElPagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="total"
          layout="total, sizes, prev, pager, next"
          @size-change="fetchList"
          @current-change="fetchList"
        />
      </div>

      <ElEmpty v-if="!loading && list.length === 0" description="暂无评论数据" />
    </ElCard>

    <ElDialog
      v-model="contentDialogVisible"
      title="评论详情"
      width="520px"
      class="content-dialog"
    >
      <template v-if="currentRow">
        <ElDescriptions :column="1" border size="small">
          <ElDescriptionsItem label="景点">{{ currentRow.scenic_name }}</ElDescriptionsItem>
          <ElDescriptionsItem label="发布用户">{{ currentRow.username }}</ElDescriptionsItem>
          <ElDescriptionsItem label="IP地址">{{ currentRow.ip_address || '—' }}</ElDescriptionsItem>
          <ElDescriptionsItem label="评分">
            <ElRate
              :model-value="currentRow.rating ?? 0"
              disabled
              :max="5"
              show-score
              text-color="#e6a23c"
              score-template="{value} 星"
            />
          </ElDescriptionsItem>
          <ElDescriptionsItem label="发布时间">{{ currentRow.created_at }}</ElDescriptionsItem>
          <ElDescriptionsItem label="评论内容">
            <div class="content-full">{{ currentRow.content || '—' }}</div>
          </ElDescriptionsItem>
        </ElDescriptions>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  fetchAllComments,
  deleteComment,
  approveComment
} from '@/api/interaction'
import type { CommentManageItem } from '@/api/interaction'

defineOptions({ name: 'ScenicComment' })

const loading = ref(false)
const list = ref<CommentManageItem[]>([])
const contentDialogVisible = ref(false)
const currentRow = ref<CommentManageItem | null>(null)

const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchKeyword = ref('')

function tableRowClassName({ row }: { row: CommentManageItem }) {
  if (row.audit_status === 0) return 'row-pending'
  return ''
}

async function fetchList() {
  loading.value = true
  try {
    const res = await fetchAllComments({
      page: page.value,
      page_size: pageSize.value,
      keyword: searchKeyword.value?.trim() || undefined
    }) as { code?: number; data?: { list?: CommentManageItem[]; total?: number } }
    const data = res?.data
    list.value = Array.isArray(data?.list) ? data.list : []
    total.value = data?.total ?? 0
  } catch {
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  fetchList()
}

function handleReset() {
  searchKeyword.value = ''
  page.value = 1
  fetchList()
}

function openContentDialog(row: CommentManageItem) {
  currentRow.value = row
  contentDialogVisible.value = true
}

function handleApprove(row: CommentManageItem) {
  ElMessageBox.confirm('确定通过该评论吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'info'
  }).then(async () => {
    try {
      const res = await approveComment(row.id) as { code?: number; msg?: string }
      if (res?.code === 200) {
        ElMessage.success(res.msg ?? '已通过')
        await fetchList()
      }
    } catch {
      // 由 http 统一提示
    }
  }).catch(() => {})
}

function handleShield(row: CommentManageItem) {
  ElMessageBox.confirm('确定屏蔽该评论吗？屏蔽后将不再展示。', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      const res = await deleteComment(row.id) as { code?: number; msg?: string }
      if (res?.code === 200) {
        ElMessage.success(res.msg ?? '已屏蔽')
        await fetchList()
      }
    } catch {
      // 由 http 统一提示
    }
  }).catch(() => {})
}

onMounted(() => {
  fetchList()
})
</script>

<style lang="scss" scoped>
.comment-page {
  padding: 0;
}

.comment-card {
  border-radius: 8px;

  :deep(.el-card__header) {
    padding: 16px 20px;
  }

  .card-header {
    font-size: 16px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }
}

.search-area {
  margin-bottom: 16px;

  .search-form {
    margin-bottom: 0;
  }
}

.btn-primary-green {
  --el-button-bg-color: #2d5d3b;
  --el-button-border-color: #2d5d3b;
  --el-button-hover-bg-color: #3d7d4b;
  --el-button-hover-border-color: #3d7d4b;
}

.comment-table {
  font-size: 14px;

  :deep(.el-table__inner-wrapper) {
    table-layout: fixed;
  }

  :deep(.row-pending) {
    background-color: rgba(230, 162, 60, 0.08) !important;
  }

  .rate-cell {
    padding: 4px 10px 4px 0;
    margin-right: 10px;
  }

  .content-preview {
    cursor: pointer;
    color: var(--el-color-primary);
    &:hover {
      text-decoration: underline;
    }
  }

  .content-shielded {
    color: var(--el-text-color-placeholder) !important;
    text-decoration: line-through;
  }

  .text-muted {
    color: var(--el-text-color-placeholder);
  }
}

.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.content-dialog {
  .content-full {
    white-space: pre-wrap;
    word-break: break-word;
    max-height: 240px;
    overflow-y: auto;
    color: var(--el-text-color-regular);
  }
}

.btn-link-green {
  color: #2d5d3b;
  &:hover {
    color: #3d7d4b;
  }
}
</style>
