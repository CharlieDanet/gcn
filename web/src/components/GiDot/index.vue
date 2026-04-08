<template>
  <span class="gi-dot" :class="[`gi-dot--${type}`, { 'gi-dot--anim': animation }]" />
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    type?: 'success' | 'warning' | 'danger' | 'primary' | 'normal' | 'info'
    animation?: boolean
  }>(),
  {
    type: 'normal',
    animation: true
  }
)
</script>

<style scoped lang="scss">
.gi-dot {
  display: inline-block;
  flex-shrink: 0;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--color-fill-4);
}

.gi-dot--success {
  background: rgb(var(--green-6));
}

.gi-dot--warning {
  background: rgb(var(--orange-6));
}

.gi-dot--danger {
  background: rgb(var(--red-6));
}

.gi-dot--primary {
  background: rgb(var(--arcoblue-6));
}

.gi-dot--normal {
  background: var(--color-fill-3);
}

.gi-dot--info {
  background: rgb(var(--arcoblue-6));
}

.gi-dot--anim.gi-dot--success {
  box-shadow: 0 0 0 2px rgba(var(--green-6), 0.2);
}
</style>
