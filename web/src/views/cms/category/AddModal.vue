<template>
  <a-modal
    v-model:visible="visible"
    :title="modalTitle"
    :width="isMobile ? '100%' : 420"
    :align-center="!isMobile"
    :top="isMobile ? 'auto' : undefined"
    :modal-class="['cms-category-add-modal', { 'cms-category-add-modal--sheet': isMobile }]"
    :modal-style="sheetModalStyle"
    :body-style="bodyStyle"
    unmount-on-close
    :mask-closable="true"
    @cancel="onCancel"
  >
    <a-form
      ref="formRef"
      :model="form"
      layout="vertical"
      :size="isMobile ? 'large' : 'medium'"
      class="category-form"
    >
      <a-form-item
        field="name"
        label="分类名称"
        :rules="[{ required: true, message: '请输入分类名称' }]"
      >
        <a-input v-model="form.name" placeholder="分类名称" allow-clear maxlength="100" />
      </a-form-item>
      <a-form-item field="icon" label="图标">
        <a-input v-model="form.icon" placeholder="图标类名或 URL（选填）" allow-clear />
      </a-form-item>
      <a-form-item field="sort" label="排序">
        <a-input-number v-model="form.sort" :min="0" :max="9999" mode="button" class="field-block" />
      </a-form-item>
      <a-form-item field="isShow" label="是否显示">
        <a-radio-group v-model="form.isShow" type="button" class="field-block">
          <a-radio :value="1">显示</a-radio>
          <a-radio :value="0">隐藏</a-radio>
        </a-radio-group>
      </a-form-item>
    </a-form>

    <template #footer>
      <div class="modal-footer-inner" :class="{ 'is-mobile-footer': isMobile }">
        <a-button :long="isMobile" class="footer-btn" @click="onCancel">取消</a-button>
        <a-button :long="isMobile" type="primary" class="footer-btn" :loading="saving" @click="submitForm">
          确定
        </a-button>
      </div>
    </template>
  </a-modal>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch, type CSSProperties } from 'vue'
import { useBreakpoints, breakpointsAntDesign } from '@vueuse/core'
import type { FormInstance } from '@arco-design/web-vue'
import { Message } from '@arco-design/web-vue'
import { normalizeIsShow, saveCategory, type CmsCategoryItem } from '@/apis/cms/category'
import { useResetReactive } from '@/hooks'

defineOptions({ name: 'CategoryAddModal' })

const visible = defineModel<boolean>('visible', { required: true })

const props = defineProps<{
  /** 传入则为编辑，否则为新增 */
  editRecord: CmsCategoryItem | null
}>()

const emit = defineEmits<{
  success: []
}>()

const breakpoints = useBreakpoints(breakpointsAntDesign)
const isMobile = breakpoints.smaller('md')

const [form, resetForm] = useResetReactive(() => ({
  id: null as string | null,
  name: '',
  icon: '',
  sort: 0,
  /** 仅使用数字 0 | 1，禁止布尔 */
  isShow: 1 as number
}))

const formRef = ref<FormInstance>()
const saving = ref(false)

const modalTitle = computed(() => (props.editRecord ? '修改分类' : '新增分类'))

const sheetModalStyle = computed<CSSProperties>(() =>
  isMobile.value
    ? {
        margin: 0,
        maxWidth: '100%',
        borderRadius: '16px 16px 0 0',
        overflow: 'hidden'
      }
    : {}
)

const bodyStyle = computed<CSSProperties>(() => ({
  maxHeight: isMobile.value ? 'min(72vh, 100%)' : '70vh',
  overflowY: 'auto',
  paddingBottom: isMobile.value ? 8 : 16
}))

watch(
  () => [visible.value, props.editRecord] as const,
  ([vis]) => {
    if (!vis) return
    void nextTick(() => {
      resetForm()
      formRef.value?.clearValidate()
      const rec = props.editRecord
      if (rec) {
        form.id = rec.id
        form.name = rec.name ?? ''
        form.icon = (rec.icon as string) ?? ''
        form.sort = Number(rec.sort) || 0
        form.isShow = normalizeIsShow(rec.is_show)
      }
    })
  }
)

function onCancel() {
  visible.value = false
}

async function submitForm() {
  const errors = await formRef.value?.validate()
  if (errors) return
  saving.value = true
  try {
    await saveCategory({
      id: form.id,
      name: form.name,
      icon: form.icon || undefined,
      sort: form.sort,
      is_show: normalizeIsShow(form.isShow)
    })
    Message.success(props.editRecord ? '更新成功' : '新增成功')
    visible.value = false
    emit('success')
  } catch {
    Message.error('保存失败')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped lang="scss">
.category-form {
  /* 垂直布局 + 全宽控件，便于拇指操作 */
  :deep(.arco-form-item) {
    margin-bottom: 20px;
  }

  :deep(.arco-input-wrapper),
  :deep(.arco-textarea-wrapper) {
    width: 100%;
  }
}

.field-block {
  display: block;
  width: 100%;
}

.category-form :deep(.arco-input-number) {
  width: 100%;
}

.modal-footer-inner {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: flex-end;

  &.is-mobile-footer {
    flex-direction: column;

    .footer-btn {
      width: 100%;
      height: 44px;
    }
  }
}

.footer-btn {
  min-width: 96px;
}
</style>

<!-- Modal 挂载到 body，需非 scoped 覆盖 Arco 容器（底部抽屉对齐） -->
<style lang="scss">
.arco-modal-wrapper:has(.cms-category-add-modal--sheet) {
  align-items: flex-end;
  padding: 0;
}

.cms-category-add-modal--sheet.arco-modal {
  top: auto !important;
  bottom: 0;
  left: 0;
  right: 0;
  margin: 0 auto;
  transform: translateY(0) !important;
  padding-bottom: env(safe-area-inset-bottom, 0px);
}

.cms-category-add-modal--sheet .arco-modal-header {
  border-radius: 16px 16px 0 0;
}

.cms-category-add-modal--sheet .arco-modal-body {
  touch-action: manipulation;
}
</style>
