<template>
  <div class="category-page">
    <ElCard shadow="never" class="category-card">
      <template #header>
        <div class="card-header">
          <span>景点分类管理</span>
          <ElButton type="primary" class="btn-primary-green" @click="handleAdd">
            新增分类
          </ElButton>
        </div>
      </template>

      <ElTable
        v-loading="loading"
        :data="tableData"
        stripe
        row-key="id"
        class="category-table"
      >
        <ElTableColumn prop="id" label="分类 ID" width="280" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="id-text">{{ row.id }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="分类名称" min-width="140">
          <template #default="{ row }">
            <ElTag type="success" size="default" effect="plain" class="tag-green">
              {{ row.name }}
            </ElTag>
          </template>
        </ElTableColumn>
        <ElTableColumn label="图标" width="120">
          <template #default="{ row }">
            <span v-if="row.icon" class="icon-cell">{{ row.icon }}</span>
            <span v-else class="text-muted">—</span>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="sort" label="排序" width="88" align="center" />
        <ElTableColumn prop="created_at" label="创建时间" width="170" />
        <ElTableColumn label="操作" width="160" fixed="right" align="center">
          <template #default="{ row }">
            <ElButton type="primary" link class="btn-link-green" @click="handleEdit(row)">
              编辑
            </ElButton>
            <ElButton type="danger" link @click="handleDelete(row)">删除</ElButton>
          </template>
        </ElTableColumn>
      </ElTable>

      <ElEmpty v-if="!loading && tableData.length === 0" description="暂无分类">
        <ElButton type="primary" class="btn-primary-green" @click="handleAdd">点击添加</ElButton>
      </ElEmpty>
    </ElCard>

    <ElDialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑分类' : '新增分类'"
      width="480px"
      class="category-dialog"
      @close="resetForm"
    >
      <ElForm ref="formRef" :model="form" :rules="rules" label-width="80px">
        <ElFormItem label="分类名称" prop="name">
          <ElInput v-model="form.name" placeholder="请输入分类名称" maxlength="100" show-word-limit />
        </ElFormItem>
        <ElFormItem label="图标" prop="icon">
          <ElInput v-model="form.icon" placeholder="图标类名或 URL（选填）" />
        </ElFormItem>
        <ElFormItem label="排序" prop="sort">
          <ElInputNumber v-model="form.sort" :min="0" :max="9999" controls-position="right" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="dialogVisible = false">取消</ElButton>
        <ElButton type="primary" class="btn-primary-green" :loading="saving" @click="handleSubmit">
          确定
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import {
  fetchScenicCategories,
  saveScenicCategory,
  deleteScenicCategory
} from '@/api/scenic'
import type { ScenicCategoryItem } from '@/api/scenic'

defineOptions({ name: 'ScenicCategory' })

const loading = ref(false)
const tableData = ref<ScenicCategoryItem[]>([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formRef = ref<FormInstance>()

const form = reactive({
  id: '' as string | null,
  name: '',
  icon: '',
  sort: 0
})

const rules: FormRules = {
  name: [
    { required: true, message: '请输入分类名称', trigger: 'blur' },
    { min: 1, max: 100, message: '长度 1～100 个字符', trigger: 'blur' }
  ]
}

async function fetchList() {
  loading.value = true
  try {
    const res = await fetchScenicCategories() as { code?: number; data?: ScenicCategoryItem[] }
    const data = res?.data
    tableData.value = Array.isArray(data) ? data : []
  } catch {
    tableData.value = []
  } finally {
    loading.value = false
  }
}

function handleAdd() {
  isEdit.value = false
  form.id = null
  form.name = ''
  form.icon = ''
  form.sort = 0
  dialogVisible.value = true
}

function handleEdit(row: ScenicCategoryItem) {
  isEdit.value = true
  form.id = row.id
  form.name = row.name ?? ''
  form.icon = row.icon ?? ''
  form.sort = row.sort ?? 0
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.name = ''
  form.icon = ''
  form.sort = 0
  formRef.value?.resetFields()
}

function handleSubmit() {
  formRef.value?.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      const res = await saveScenicCategory({
        id: form.id || undefined,
        name: form.name.trim(),
        icon: form.icon?.trim() || undefined,
        sort: form.sort
      }) as { code?: number; msg?: string }
      if (res?.code === 200) {
        ElMessage.success(res.msg ?? '保存成功')
        dialogVisible.value = false
        await fetchList()
      }
    } catch {
      // 请求失败由 http 统一提示
    } finally {
      saving.value = false
    }
  })
}

function handleDelete(row: ScenicCategoryItem) {
  ElMessageBox.confirm(`确定删除分类「${row.name}」吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      const res = await deleteScenicCategory(row.id) as { code?: number; msg?: string }
      if (res?.code === 200) {
        ElMessage.success(res.msg ?? '已删除')
        await fetchList()
      }
    } catch {
      // 请求失败由 http 统一提示
    }
  }).catch(() => {})
}

onMounted(() => {
  fetchList()
})
</script>

<style lang="scss" scoped>
.category-page {
  padding: 0;
}

.category-card {
  border-radius: 8px;

  :deep(.el-card__header) {
    padding: 16px 20px;
  }

  .card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;

    span {
      font-size: 16px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }
  }
}

.category-table {
  .id-text {
    font-family: var(--el-font-family-mono);
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }

  .tag-green {
    --el-tag-text-color: #2d5d3b;
    --el-tag-border-color: #67c23a;
    --el-tag-bg-color: rgba(103, 194, 58, 0.1);
  }

  .icon-cell {
    font-size: 13px;
    color: var(--el-text-color-regular);
  }

  .text-muted {
    color: var(--el-text-color-placeholder);
  }
}

.btn-primary-green {
  --el-button-bg-color: #2d5d3b;
  --el-button-border-color: #2d5d3b;
  --el-button-hover-bg-color: #3d7d4b;
  --el-button-hover-border-color: #3d7d4b;
}

.btn-link-green {
  color: #2d5d3b;

  &:hover {
    color: #3d7d4b;
  }
}
</style>
