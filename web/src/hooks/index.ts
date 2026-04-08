import { Message } from '@arco-design/web-vue'
import { reactive, ref, type Ref } from 'vue'

export { useResetReactive } from './useResetReactive'

export interface UseTableOptions<T extends { id: string }> {
  immediate?: boolean
  remove?: (id: string) => Promise<unknown>
}

export function useTable<T extends { id: string }>(
  fetcher: (params: { page: number; size: number }) => Promise<{ list: T[]; total: number }>,
  options?: UseTableOptions<T>
) {
  const loading = ref(false)
  const tableData = ref<T[]>([]) as Ref<T[]>

  const pagination = reactive({
    current: 1,
    pageSize: 10,
    total: 0,
    showTotal: true,
    showPageSize: true,
    onChange(page: number) {
      pagination.current = page
      void search()
    },
    onPageSizeChange(size: number) {
      pagination.pageSize = size
      pagination.current = 1
      void search()
    }
  })

  async function search() {
    loading.value = true
    try {
      const { list, total } = await fetcher({
        page: pagination.current,
        size: pagination.pageSize
      })
      tableData.value = list
      pagination.total = total
    } catch {
      tableData.value = []
      pagination.total = 0
    } finally {
      loading.value = false
    }
  }

  async function handleDelete(record: T) {
    if (!options?.remove) return
    await options.remove(record.id)
    Message.success('已删除')
    await search()
  }

  if (options?.immediate !== false) {
    void search()
  }

  return {
    loading,
    tableData,
    pagination,
    search,
    handleDelete
  }
}
