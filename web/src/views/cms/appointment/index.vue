<template>
  <div class="app-container" :class="{ 'is-mobile': isMobile }">
    <div class="table-toolbar">
      <div class="toolbar-left">
        <a-space wrap :size="8">
          <a-input
            v-model="queryForm.name"
            placeholder="客户姓名"
            allow-clear
            :style="{ width: isMobile ? '100%' : '140px' }"
          />
          <a-input
            v-model="queryForm.phone"
            placeholder="联系电话"
            allow-clear
            :style="{ width: isMobile ? '100%' : '160px' }"
          />
          <a-select
            v-model="queryForm.status"
            placeholder="预约状态"
            :options="statusSelectOptions"
            allow-clear
            :style="{ width: isMobile ? '100%' : '160px' }"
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
        </a-space>
      </div>
    </div>

    <transition name="view-fade" mode="out-in">
      <div v-if="!isMobile" key="desktop" class="table-view">
        <GiTable
          title="预约咨询管理"
          row-key="id"
          :columns="columns"
          :data="appointmentList"
          :loading="loading"
          :pagination="pagination"
          @refresh="search"
          @page-change="search"
          @page-size-change="search"
        >
          <template #status="{ record }">
            <a-space :size="6">
              <GiDot :type="getStatusType(Number(record.status))" :animation="false" />
              <span>{{ getDictLabel(appointment_status, record.status) }}</span>
            </a-space>
          </template>
          <template #gender="{ record }">
            {{ getDictLabel(user_gender, record.gender) }}
          </template>
          <template #action="{ record }">
            <a-space>
              <a-button
                v-if="Number(record.status) === 1"
                type="text"
                size="mini"
                @click="handleStatusUpdate(record, 2)"
              >
                <template #icon>
                  <icon-phone />
                </template>
                标记跟进
              </a-button>
              <a-button type="text" size="mini" @click="onDetail(record)">详情</a-button>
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
            v-for="item in appointmentList"
            :key="item.id"
            class="jz-card-item"
            @click="onDetail(item)"
          >
            <div class="jz-card-inner">
              <div class="jz-card-header">
                <span class="jz-card-name">{{ item.name }}</span>
                <GiDot :type="getStatusType(Number(item.status))" />
              </div>
              <div class="jz-card-info">
                <div class="info-line">
                  <icon-phone />
                  <span>{{ item.phone }}</span>
                </div>
                <div class="info-line">
                  <icon-clock-circle />
                  <span>{{ item.contactTime }}</span>
                </div>
              </div>
              <div class="jz-card-status">
                {{ getDictLabel(appointment_status, item.status) }}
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

    <a-drawer
      v-model:visible="detailVisible"
      :title="isMobile ? '' : '预约详情'"
      :width="isMobile ? '100%' : '500px'"
      :placement="isMobile ? 'bottom' : 'right'"
      :header="!isMobile"
      :footer="false"
      unmount-on-close
      class="adaptive-drawer"
    >
      <div v-if="isMobile" class="drawer-handle" />
      <div class="detail-content">
        <h3 v-if="isMobile" class="mobile-detail-title">预约详情</h3>
        <a-descriptions :column="1" bordered size="medium">
          <a-descriptions-item label="客户姓名">{{ currentRecord.name }}</a-descriptions-item>
          <a-descriptions-item label="联系电话">{{ currentRecord.phone }}</a-descriptions-item>
          <a-descriptions-item label="预约时间">{{ currentRecord.contactTime }}</a-descriptions-item>
          <a-descriptions-item label="状态">
            <a-tag :color="getStatusTagColor(Number(currentRecord.status))">
              {{ getDictLabel(appointment_status, currentRecord.status) }}
            </a-tag>
          </a-descriptions-item>
          <a-descriptions-item label="备注">
            <div class="memo-box">{{ currentRecord.description || '无备注' }}</div>
          </a-descriptions-item>
        </a-descriptions>
      </div>
    </a-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useBreakpoints, breakpointsAntDesign } from '@vueuse/core'
import type { TableColumnData } from '@arco-design/web-vue'
import { Message } from '@arco-design/web-vue'
import { deleteAppointment, listAppointment, updateAppointmentStatus, type AppointmentItem } from '@/apis/cms/appointment'
import { useDict, type DictItem } from '@/hooks/app'
import { useTable } from '@/hooks'
import GiTable from '@/components/GiTable/index.vue'
import GiDot from '@/components/GiDot/index.vue'

defineOptions({ name: 'AppointmentManagement' })

const breakpoints = useBreakpoints(breakpointsAntDesign)
const isMobile = breakpoints.smaller('md')

const { appointment_status, user_gender } = useDict('appointment_status', 'user_gender')

const queryForm = reactive({
  name: '',
  phone: '',
  status: undefined as number | undefined
})

const statusSelectOptions = computed(() =>
  (appointment_status.value ?? []).map((i) => ({ label: i.label, value: Number(i.value) }))
)

const {
  loading,
  tableData: appointmentList,
  pagination,
  search,
  handleDelete
} = useTable<AppointmentItem>(
  ({ page, size }) => listAppointment({ ...queryForm, page, size }),
  {
    immediate: true,
    remove: deleteAppointment
  }
)

function getDictLabel(dict: DictItem[] | undefined, value: unknown) {
  const list = dict ?? []
  const nv = Number(value)
  const hit = list.find((d) => d.value === value || d.value === nv || String(d.value) === String(value))
  return hit?.label ?? String(value ?? '-')
}

function reset() {
  queryForm.name = ''
  queryForm.phone = ''
  queryForm.status = undefined
  pagination.current = 1
  void search()
}

async function onDelete(record: AppointmentItem) {
  try {
    await handleDelete(record)
  } catch {
    Message.error('删除失败')
  }
}

const detailVisible = ref(false)
const currentRecord = ref<Partial<AppointmentItem>>({})

function onDetail(record: AppointmentItem) {
  currentRecord.value = { ...record }
  detailVisible.value = true
}

function getStatusType(status: number): 'primary' | 'warning' | 'success' | 'danger' | 'info' | 'normal' {
  const map: Record<number, 'primary' | 'warning' | 'success' | 'danger'> = {
    1: 'primary',
    2: 'warning',
    3: 'success',
    4: 'danger'
  }
  return map[status] ?? 'info'
}

function getStatusTagColor(status: number): string {
  const map: Record<number, string> = {
    1: 'arcoblue',
    2: 'orange',
    3: 'green',
    4: 'red'
  }
  return map[status] ?? 'gray'
}

async function handleStatusUpdate(record: AppointmentItem, status: number) {
  try {
    await updateAppointmentStatus(record.id, status)
    Message.success('状态已更新')
    await search()
    if (detailVisible.value && currentRecord.value.id === record.id) {
      currentRecord.value = { ...currentRecord.value, status }
    }
  } catch {
    Message.error('更新失败')
  }
}

const columns: TableColumnData[] = [
  { title: '客户姓名', dataIndex: 'name', width: 110 },
  { title: '性别', slotName: 'gender', width: 80 },
  { title: '联系电话', dataIndex: 'phone', width: 130 },
  { title: '预约时间', dataIndex: 'contactTime', minWidth: 160 },
  { title: '状态', slotName: 'status', width: 130 },
  { title: '操作', slotName: 'action', width: 220, fixed: 'right' }
]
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
  padding: 16px;
  margin-bottom: 12px;
  background: var(--color-bg-2);
  border: 1px solid var(--color-border-1);
  border-radius: 16px;
  transition: all 0.2s;

  &:active {
    background: var(--color-fill-2);
    transform: scale(0.98);
  }

  .jz-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;

    .jz-card-name {
      font-size: 16px;
      font-weight: 600;
    }
  }

  .jz-card-info {
    margin: 12px 0;

    .info-line {
      display: flex;
      gap: 8px;
      align-items: center;
      margin-top: 4px;
      font-size: 13px;
      color: var(--color-text-3);
    }
  }

  .jz-card-status {
    font-size: 13px;
    color: var(--color-text-2);
  }
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 8px;
}

.drawer-handle {
  width: 40px;
  height: 4px;
  margin: 10px auto;
  background: var(--color-fill-4);
  border-radius: 2px;
}

.mobile-detail-title {
  margin-bottom: 20px;
  text-align: center;
}

.memo-box {
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
