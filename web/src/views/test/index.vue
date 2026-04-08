<template>
  <div class="test-page">
    <p class="test-message">测试页面已成功加载</p>
  </div>
</template>

<script setup lang="ts">
  defineOptions({ name: 'TestIndex' })
</script>

<style lang="scss" scoped>
  .test-page {
    padding: 24px;

    .test-message {
      font-size: 16px;
      color: var(--el-text-color-primary);
    }
  }
</style>
