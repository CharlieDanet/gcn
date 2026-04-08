<template>
  <div class="scenic-page">
    <ElCard shadow="never" class="scenic-card">
      <!-- 搜索区域 -->
      <div class="search-area">
        <div class="search-row">
          <ElButton type="primary" class="btn-primary-green" @click="handleEdit()">
            新增景点
          </ElButton>
        </div>
        <ElForm :model="searchForm" inline class="search-form">
          <ElFormItem label="景点名称">
            <ElInput
              v-model="searchForm.name"
              placeholder="请输入景点名称"
              clearable
              style="width: 200px"
              @keyup.enter="handleSearch"
            />
          </ElFormItem>
          <ElFormItem label="所属分类">
            <ElSelect
              v-model="searchForm.category"
              placeholder="全部分类"
              clearable
              style="width: 140px"
            >
              <ElOption
                v-for="item in categoryOptions"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="开放状态">
            <ElSelect
              v-model="searchForm.status"
              placeholder="全部状态"
              clearable
              style="width: 120px"
            >
              <ElOption
                v-for="item in statusOptions"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem>
            <ElButton type="primary" class="btn-primary-green" :loading="searching" @click="handleSearch">
              搜索
            </ElButton>
            <ElButton @click="handleReset">重置</ElButton>
          </ElFormItem>
        </ElForm>
      </div>

      <!-- 表格 -->
      <ElTable
        v-loading="loading"
        :data="tableData"
        stripe
        row-key="id"
        class="scenic-table"
      >
        <ElTableColumn label="封面图" width="88" align="center">
          <template #default="{ row }">
            <div class="thumb-cell">
              <ElImage
                v-if="row.main_image"
                :src="row.main_image"
                :preview-src-list="[row.main_image]"
                fit="cover"
                class="thumb-img"
                preview-teleported
              />
              <span v-else class="thumb-placeholder">景</span>
            </div>
          </template>
        </ElTableColumn>
        <ElTableColumn label="景点名称" min-width="160">
          <template #default="{ row }">
            <ElLink type="primary" class="btn-link-green" :underline="false" @click="goToDetail(row)">
              {{ row.name }}
            </ElLink>
          </template>
        </ElTableColumn>
        <ElTableColumn label="门票价格" width="120" align="center">
          <template #default="{ row }">
            <span class="ticket-price">
              ¥{{ Number(row.ticket_price ?? 0).toFixed(2) }}
            </span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="分类" width="100">
          <template #default="{ row }">
            <ElTag type="success" size="small" effect="plain">
              {{ getCategoryDisplayName(row) }}
            </ElTag>
          </template>
        </ElTableColumn>
        <ElTableColumn label="标签" min-width="120">
          <template #default="{ row }">
            <ElTag v-if="row.summary" size="small" class="tag-summary">
              {{ row.summary.slice(0, 12) }}{{ row.summary.length > 12 ? '…' : '' }}
            </ElTag>
            <span v-else class="text-muted">-</span>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="opening_hours" label="开放时间" width="120" />
        <ElTableColumn label="状态" width="90">
          <template #default="{ row }">
            <ElTag :type="getStatusType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </ElTag>
          </template>
        </ElTableColumn>
        <ElTableColumn label="操作" width="140" fixed="right" align="center">
          <template #default="{ row }">
            <ElButton type="primary" link size="small" class="btn-link-green" @click="handleEdit(row)">
              编辑
            </ElButton>
            <ElButton type="danger" link size="small" @click="handleDelete(row)">
              删除
            </ElButton>
          </template>
        </ElTableColumn>
      </ElTable>

      <!-- 分页 -->
      <div class="pagination-wrap">
        <ElPagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :page-sizes="[10, 20, 50]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next"
          @size-change="fetchList"
          @current-change="fetchList"
        />
      </div>
    </ElCard>

    <!-- 新增/编辑弹窗：两列布局 + 封面图上传 -->
    <ElDialog
      v-model="editVisible"
      :title="editFormId ? '编辑景点' : '新增景点'"
      width="720px"
      class="scenic-dialog"
      destroy-on-close
      @close="handleEditClose"
    >
      <ScenicForm
        ref="scenicFormRef"
        v-model="scenicFormModel"
        :category-options="categoryList"
      />
      <template #footer>
        <ElButton @click="editVisible = false">取消</ElButton>
        <ElButton type="primary" class="btn-primary-green" :loading="saveLoading" @click="handleSaveEdit">
          确定
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchScenicList, deleteScenic, saveScenic, fetchScenicCategories } from '@/api/scenic'
import type { ScenicListItem, ScenicCategoryItem } from '@/api/scenic'
import ScenicForm from './components/ScenicForm.vue'
import type { ScenicFormModel } from './components/ScenicForm.vue'

defineOptions({ name: 'scenic_list' })

const router = useRouter()

const loading = ref(false)
const saveLoading = ref(false)
const searching = ref(false)
let searchTimer: ReturnType<typeof setTimeout> | null = null
const listData = ref<ScenicListItem[]>([])
const searchForm = reactive({
  name: '',
  category: null as number | null,
  status: null as number | null
})

const pagination = reactive({
  page: 1,
  size: 10,
  total: 0
})

const categoryOptions = [
  { value: 1, label: '户内' },
  { value: 2, label: '户外' },
  { value: 3, label: '混合' },
  { value: 4, label: '自然' },
  { value: 5, label: '野地' },
  { value: 6, label: '乡村' }
]

/** 分类挂载：从接口获取的分类列表（id + name），用于弹窗选择与列表展示 */
const categoryList = ref<{ id: string; name: string }[]>([])

const statusOptions = [
  { value: 0, label: '下架' },
  { value: 1, label: '营业' },
  { value: 2, label: '维护' },
  { value: 3, label: '封禁' }
]

const tableData = computed(() => {
  const start = (pagination.page - 1) * pagination.size
  return listData.value.slice(start, start + pagination.size)
})

function getCategoryLabel(category: number) {
  const map: Record<number, string> = {
    1: '历史古迹',
    3: '农家体验',
    4: '自然风光',
    6: '民俗文化'
  }
  return map[category] ?? categoryOptions.find((o) => o.value === category)?.label ?? '-'
}

/** 根据 category_id 从 categoryList 匹配名称；无则回退到 category 枚举展示 */
function getCategoryDisplayName(row: ScenicListItem) {
  const id = (row as any).category_id
  if (id && categoryList.value.length) {
    const found = categoryList.value.find((c) => c.id === id)
    if (found?.name) return found.name
  }
  return getCategoryLabel(row.category)
}

function getStatusLabel(status: number) {
  return statusOptions.find((o) => o.value === status)?.label ?? '-'
}

function getStatusType(status: number) {
  const map: Record<number, 'success' | 'info' | 'warning' | 'danger'> = {
    0: 'info',
    1: 'success',
    2: 'warning',
    3: 'danger'
  }
  return map[status] ?? 'info'
}

async function fetchList() {
  loading.value = true
  try {
    const res = await fetchScenicList({
      name: searchForm.name || undefined,
      category: searchForm.category ?? undefined,
      status: searchForm.status ?? undefined
    })
    const data = (res as { data?: ScenicListItem[] }).data
    listData.value = Array.isArray(data) ? data : []
    pagination.total = listData.value.length
  } catch (e) {
    listData.value = []
    pagination.total = 0
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  if (searchTimer) {
    clearTimeout(searchTimer)
  }
  searching.value = true
  searchTimer = setTimeout(async () => {
    pagination.page = 1
    await fetchList()
    searching.value = false
    searchTimer = null
  }, 300)
}

function handleReset() {
  if (searchTimer) {
    clearTimeout(searchTimer)
    searchTimer = null
  }
  searching.value = false
  searchForm.name = ''
  searchForm.category = null
  searchForm.status = null
  pagination.page = 1
  fetchList()
}

function goToDetail(row: ScenicListItem) {
  router.push({
    name: 'scenic_detail',
    params: { id: row.id }
  })
}

// 新增/编辑
const editVisible = ref(false)
const editFormId = ref('')
const scenicFormRef = ref<InstanceType<typeof ScenicForm> | null>(null)
const scenicFormModel = ref<Partial<ScenicFormModel> | null>(null)
const editingRow = ref<ScenicListItem | null>(null)

function handleEdit(row?: ScenicListItem | null) {
  editingRow.value = row ?? null
  editFormId.value = row?.id ?? ''
  scenicFormModel.value = row
    ? {
        id: row.id,
        name: row.name,
        category: row.category,
        category_id: (row as any).category_id ?? null,
        summary: row.summary ?? '',
        main_image: row.main_image ?? null,
        opening_hours: row.opening_hours || '09:00-18:00',
        status: row.status,
        ticket_price: Number(row.ticket_price) || 0
      }
    : {
        name: '',
        category: 4,
        category_id: null,
        summary: '',
        main_image: null,
        opening_hours: '09:00-18:00',
        status: 1,
        ticket_price: 0
      }
  editVisible.value = true
}

function handleEditClose() {
  scenicFormRef.value?.resetFields()
  scenicFormModel.value = null
  editFormId.value = ''
  editingRow.value = null
}

async function handleSaveEdit() {
  const valid = await scenicFormRef.value?.validate().catch(() => false)
  if (!valid) return
  const form = scenicFormRef.value?.getForm()
  if (!form) return
  saveLoading.value = true
  const row = editingRow.value
  try {
    await saveScenic({
      id: editFormId.value || undefined,
      name: form.name,
      category: form.category,
      category_id: form.category_id ?? undefined,
      status: form.status,
      opening_hours: form.opening_hours,
      summary: form.summary ?? '',
      main_image: form.main_image ?? null,
      description: null,
      images: [],
      dim_score_1: row?.dim_score_1 ?? 0,
      dim_score_2: row?.dim_score_2 ?? 0,
      dim_score_3: row?.dim_score_3 ?? 0,
      dim_score_4: row?.dim_score_4 ?? 0,
      dim_score_5: row?.dim_score_5 ?? 0,
      ticket_price: form.ticket_price ?? 0,
      address: null,
      longitude: null,
      latitude: null
    })
    ElMessage.success('保存成功')
    editVisible.value = false
    fetchList()
  } catch (_e) {
    // 错误由 http 统一展示
  } finally {
    saveLoading.value = false
  }
}

function handleDelete(row: ScenicListItem) {
  ElMessageBox.confirm(`确定要下架景点「${row.name}」吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await deleteScenic(row.id)
      ElMessage.success('已下架')
      fetchList()
    } catch (_e) {
      // 错误由 http 统一展示
    }
  }).catch(() => {})
}

function loadCategories() {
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

onMounted(() => {
  fetchList()
  loadCategories()
})

onBeforeUnmount(() => {
  if (searchTimer) {
    clearTimeout(searchTimer)
  }
})
</script>

<style lang="scss" scoped>
.scenic-page {
  padding: 0;
}

.scenic-card {
  border-radius: 8px;
}

.search-area {
  margin-bottom: 16px;
}

.search-row {
  margin-bottom: 12px;
}

.search-form {
  margin-bottom: 0;
}

.scenic-table {
  margin-bottom: 16px;
}

.thumb-cell {
  width: 56px;
  height: 56px;
  margin: 0 auto;
  border-radius: 6px;
  overflow: hidden;
  background: var(--el-fill-color-light);
}

.thumb-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.ticket-price {
  color: #d97706;
  font-weight: 600;
}

.thumb-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  font-size: 18px;
  font-weight: 600;
  color: #2d5d3b;
  background: rgba(45, 93, 59, 0.08);
}

.tag-summary {
  max-width: 100%;
}

.text-muted {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
}

/* 乡村绿主题按钮 */
.btn-primary-green,
:deep(.btn-primary-green) {
  --el-button-bg-color: #2d5d3b;
  --el-button-border-color: #2d5d3b;
  --el-button-hover-bg-color: #3d7d4b;
  --el-button-hover-border-color: #3d7d4b;
}

.btn-link-green {
  color: #2d5d3b;
}

.btn-link-green:hover {
  color: #3d7d4b;
}
</style>
