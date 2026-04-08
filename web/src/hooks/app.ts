import { ref, type Ref } from 'vue'

export type DictItem = { label: string; value: string | number }

const FALLBACK_DICT: Record<string, DictItem[]> = {
  appointment_status: [
    { label: '待处理', value: 1 },
    { label: '跟进中', value: 2 },
    { label: '已完成', value: 3 },
    { label: '已取消', value: 4 }
  ],
  user_gender: [
    { label: '未知', value: 0 },
    { label: '男', value: 1 },
    { label: '女', value: 2 }
  ]
}

/** 字典（可先写死，后续可接后端 /dict） */
export function useDict<K extends string>(...keys: K[]) {
  const result = {} as Record<K, Ref<DictItem[]>>
  for (const key of keys) {
    result[key] = ref<DictItem[]>(FALLBACK_DICT[key] ?? []) as Ref<DictItem[]>
  }
  return result
}
