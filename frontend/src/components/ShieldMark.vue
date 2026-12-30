<script setup>
defineProps({ size: { type: Number, default: 42 } })
</script>

<template>
  <img class="shield" src="./brand.svg" alt="" :height="size" :width="Math.round(size * 40 / 44)" />
</template>

<style scoped>
.shield{display:block;object-fit:contain;flex:none}
</style>
