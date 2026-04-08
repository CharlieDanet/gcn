<template>
  <div class="scenic-form">
    <ElRow :gutter="24">
      <!-- 左侧：基本信息 -->
      <ElCol :xs="24" :md="14">
        <ElForm
          ref="formRef"
          :model="form"
          :rules="rules"
          label-width="100px"
          class="form-left"
        >
          <ElFormItem label="景点名称" prop="name">
            <ElInput
              v-model="form.name"
              placeholder="请输入景点名称"
              maxlength="100"
              show-word-limit
              clearable
            />
          </ElFormItem>
          <ElFormItem label="所属类别" prop="category">
            <ElSelect
              v-model="form.category"
              placeholder="请选择类别"
              style="width: 100%"
              clearable
            >
              <ElOption
                v-for="item in categoryOptions"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="所属分类" prop="category_id">
            <ElSelect
              v-model="form.category_id"
              placeholder="请选择景点分类"
              style="width: 100%"
              clearable
            >
              <ElOption
                v-for="item in categoryOptionsFromApi"
                :key="item.id"
                :label="item.name"
                :value="item.id"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="一句话简介" prop="summary">
            <div class="summary-block">
              <div class="summary-input-row">
                <ElInput
                  v-model="form.summary"
                  type="textarea"
                  :rows="2"
                  placeholder="简短介绍景点特色"
                  maxlength="500"
                  show-word-limit
                />
                <ElButton
                  type="primary"
                  link
                  class="btn-link-green summary-ai-icon-btn"
                  :loading="aiGenerating"
                  :disabled="!form.name?.trim()"
                  @click="generateAiSummary"
                >
                  <ElIcon :size="18"><Opportunity /></ElIcon>
                </ElButton>
              </div>
            </div>
          </ElFormItem>
          <ElFormItem label="开放时间" prop="opening_hours">
            <ElInput v-model="form.opening_hours" placeholder="09:00-18:00" />
          </ElFormItem>
          <ElFormItem label="开放状态" prop="status">
            <ElSelect v-model="form.status" placeholder="请选择" style="width: 100%">
              <ElOption
                v-for="item in statusOptions"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </ElSelect>
          </ElFormItem>
          <ElFormItem label="门票价格" prop="ticket_price">
            <ElInputNumber
              v-model="form.ticket_price"
              :min="0"
              :precision="2"
              placeholder="0"
              style="width: 100%"
            />
          </ElFormItem>
        </ElForm>
      </ElCol>

      <!-- 右侧：封面图上传与展示 -->
      <ElCol :xs="24" :md="10">
        <div class="form-right">
          <div class="upload-label">封面图</div>
          <ElUpload
            class="scenic-upload"
            :show-file-list="false"
            :http-request="handleUpload"
            accept="image/*"
            :disabled="uploading"
          >
            <div v-if="form.main_image" class="preview-wrap">
              <img :src="form.main_image" alt="封面" class="preview-img" />
              <div class="preview-mask">
                <span v-if="uploading">正在上传...</span>
                <span v-else>点击更换</span>
              </div>
            </div>
            <div v-else class="upload-placeholder">
              <ElIcon :size="48" class="upload-icon"><Plus /></ElIcon>
              <div class="upload-text">{{ uploading ? '正在上传...' : '点击上传封面' }}</div>
            </div>
          </ElUpload>
        </div>
      </ElCol>
    </ElRow>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, toRaw } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { ElMessage } from 'element-plus'
import { Plus, Opportunity } from '@element-plus/icons-vue'
import { fetchUploadFile } from '@/api/system/file'
import { fetchGenerateSummary } from '@/api/recommend'
import type { UploadRequestOptions } from 'element-plus'

/** 上传接口返回：http 层返回 { code, msg, data }，data 为 UploadResponse */
interface UploadResPayload {
  data?: { url?: string; id?: string }
}

/** 类别选项：自然风光、历史古迹、民俗文化、农家体验（对应后端 category 1-6 部分枚举） */
const categoryOptions = [
  { value: 4, label: '自然风光' },
  { value: 1, label: '历史古迹' },
  { value: 6, label: '民俗文化' },
  { value: 3, label: '农家体验' }
]

const statusOptions = [
  { value: 0, label: '下架' },
  { value: 1, label: '营业' },
  { value: 2, label: '维护' },
  { value: 3, label: '封禁' }
]

export interface ScenicFormModel {
  id?: string
  name: string
  category: number
  category_id?: string | null
  summary?: string
  main_image?: string | null
  opening_hours: string
  status: number
  ticket_price?: number
  [key: string]: unknown
}

const props = withDefaults(
  defineProps<{
    modelValue?: Partial<ScenicFormModel> | null
    /** 从接口获取的分类列表，用于「所属分类」下拉 */
    categoryOptions?: { id: string; name: string }[]
  }>(),
  { modelValue: null, categoryOptions: () => [] }
)

const formRef = ref<FormInstance>()
const uploading = ref(false)
const aiGenerating = ref(false)

const categoryOptionsFromApi = computed(() => props.categoryOptions || [])

const defaultForm: ScenicFormModel = {
  name: '',
  category: 4,
  category_id: null,
  summary: '',
  main_image: null,
  opening_hours: '09:00-18:00',
  status: 1,
  ticket_price: 0
}

const form = reactive<ScenicFormModel>({ ...defaultForm })

const rules: FormRules = {
  name: [{ required: true, message: '请输入景点名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择类别', trigger: 'change' }],
  opening_hours: [
    { required: true, message: '请输入开放时间', trigger: 'blur' },
    { pattern: /^\d{2}:\d{2}-\d{2}:\d{2}$/, message: '格式为 HH:mm-HH:mm', trigger: 'blur' }
  ],
  status: [{ required: true, message: '请选择状态', trigger: 'change' }]
}

watch(
  () => props.modelValue,
  (val) => {
    if (val) {
      Object.assign(form, defaultForm, val)
    } else {
      Object.assign(form, defaultForm)
    }
  },
  { immediate: true }
)

async function handleUpload(options: UploadRequestOptions) {
  const file = options.file
  if (!file) return
  uploading.value = true
  try {
    const res = (await fetchUploadFile(file as File, 'scenic')) as UploadResPayload
    const payload = res?.data
    if (payload?.url) {
      const url = payload.url.trim()
      form.main_image = url
      ElMessage.success('上传成功')
    }
  } finally {
    uploading.value = false
  }
}

async function generateAiSummary() {
  const scenicName = form.name?.trim()
  if (!scenicName) {
    ElMessage.warning('请先填写景点名称')
    return
  }
  aiGenerating.value = true
  try {
    const res = await fetchGenerateSummary(scenicName) as { data?: { data?: { summary?: string } } }
    const summary = res?.data?.data?.summary
    if (summary) {
      form.summary = summary
      ElMessage.success('AI 摘要已生成')
    }
  } finally {
    aiGenerating.value = false
  }
}

function validate() {
  return formRef.value?.validate()
}

function resetFields() {
  formRef.value?.resetFields()
  Object.assign(form, defaultForm)
}

defineExpose({
  validate,
  resetFields,
  getForm: () => ({ ...toRaw(form) })
})
</script>

<style lang="scss" scoped>
.scenic-form {
  padding: 0 4px;
}

.form-left {
  margin-bottom: 0;
}

.summary-block {
  width: 100%;
}

.summary-input-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  width: 100%;
}

.summary-input-row .el-textarea {
  flex: 1;
  min-width: 0;
}

.summary-ai-icon-btn {
  flex-shrink: 0;
  padding: 8px;
  color: #2d5d3b;
}

.summary-ai-icon-btn:hover {
  color: #3d7d4b;
}

.form-right {
  padding: 12px 0;
}

.upload-label {
  font-size: 14px;
  color: var(--el-text-color-regular);
  margin-bottom: 12px;
}

.scenic-upload {
  display: block;
}

.scenic-upload :deep(.el-upload) {
  display: block;
  width: 100%;
}

.preview-wrap {
  position: relative;
  width: 100%;
  max-width: 280px;
  aspect-ratio: 4/3;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--el-border-color);
  background: var(--el-fill-color-light);
}

.preview-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.preview-mask {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  color: #fff;
  font-size: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.2s;
}

.preview-wrap:hover .preview-mask {
  opacity: 1;
}

.upload-placeholder {
  width: 100%;
  max-width: 280px;
  aspect-ratio: 4/3;
  border: 1px dashed var(--el-border-color);
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 0.2s, background 0.2s;
}

.upload-placeholder:hover {
  border-color: #2d5d3b;
  background: rgba(45, 93, 59, 0.04);
}

.upload-icon {
  color: var(--el-text-color-placeholder);
  margin-bottom: 8px;
}

.upload-placeholder:hover .upload-icon {
  color: #2d5d3b;
}

.upload-text {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}
</style>
