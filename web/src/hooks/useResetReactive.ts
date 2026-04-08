import { reactive, type UnwrapNestedRefs } from 'vue'

/**
 * 可重置的 reactive 表单状态：每次 reset 会按 factory 重新生成一份默认值。
 */
export function useResetReactive<T extends Record<string, unknown>>(
  factory: () => T
): readonly [UnwrapNestedRefs<T>, () => void] {
  const build = () => ({ ...factory() })
  const state = reactive(build()) as UnwrapNestedRefs<T>
  const reset = () => {
    Object.assign(state, build())
  }
  return [state, reset] as const
}
