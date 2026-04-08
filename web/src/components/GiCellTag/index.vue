<template>
  <a-tag :color="tagColor" size="small">{{ tagText }}</a-tag>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  /** 仅接受 0 | 1，其它值会先规范为 0 或 1 */
  isShow: number
}>()

const normalized = computed<0 | 1>(() => (Number(props.isShow) === 0 ? 0 : 1))

const tagText = computed(() => (normalized.value === 1 ? '显示' : '隐藏'))
const tagColor = computed(() => (normalized.value === 1 ? 'green' : 'gray'))
</script>
