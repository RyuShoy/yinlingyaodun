<script setup>
/**
 * 盾牌标识 —— 全站统一视觉符号
 * 首页主标识、空状态插画、加载态都用它，形成记忆锚点。
 */
defineProps({
  size: { type: Number, default: 72 },
  /** ok=安全绿  warn=警示黄  danger=警示红  brand=品牌红 */
  tone: { type: String, default: 'brand' },
  /** 盾内图形：check 对勾 / alert 感叹号 / pill 药丸 / plain 无 */
  glyph: { type: String, default: 'plain' },
})
</script>

<template>
  <svg
    class="shield"
    :class="'tone-' + tone"
    :width="size"
    :height="size"
    viewBox="0 0 100 100"
    role="img"
    aria-label="银龄药盾"
  >
    <!-- 盾牌主体 -->
    <path
      d="M50 6 L88 20 V50 C88 72 70 88 50 95 C30 88 12 72 12 50 V20 Z"
      class="shield-body"
    />
    <!-- 内层描边，增加层次 -->
    <path
      d="M50 16 L79 27 V50 C79 67 65 80 50 86 C35 80 21 67 21 50 V27 Z"
      class="shield-inner"
    />

    <!-- 对勾 -->
    <path v-if="glyph === 'check'" d="M33 51 L45 63 L68 39" class="glyph" />
    <!-- 感叹号 -->
    <template v-else-if="glyph === 'alert'">
      <rect x="45.5" y="32" width="9" height="30" rx="4.5" class="glyph-fill" />
      <circle cx="50" cy="71" r="5.5" class="glyph-fill" />
    </template>
    <!-- 药丸 -->
    <template v-else-if="glyph === 'pill'">
      <rect x="34" y="42" width="32" height="17" rx="8.5" class="glyph-outline" />
      <line x1="50" y1="42" x2="50" y2="59" class="glyph-stroke" />
      <line x1="39" y1="45" x2="45" y2="45" class="glyph-stroke" />
    </template>
  </svg>
</template>

<style scoped>
.shield { display: block; }

.shield-body { fill: var(--shield-fill, var(--primary)); }
.shield-inner { fill: none; stroke: var(--shield-inner, rgba(255, 255, 255, 0.55)); stroke-width: 2.5; }
.glyph { fill: none; stroke: #fff; stroke-width: 9; stroke-linecap: round; stroke-linejoin: round; }
.glyph-fill { fill: #fff; }
.glyph-outline { fill: none; stroke: #fff; stroke-width: 5; }
.glyph-stroke { stroke: #fff; stroke-width: 4; stroke-linecap: round; }

.tone-brand  { --shield-fill: var(--primary); }
.tone-danger { --shield-fill: var(--danger); }
.tone-warn   { --shield-fill: var(--warn); }
.tone-ok     { --shield-fill: var(--safe); }
.tone-muted  { --shield-fill: var(--text-faint); }
</style>
