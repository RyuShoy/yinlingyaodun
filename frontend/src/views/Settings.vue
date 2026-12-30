<script setup>
import { inject } from 'vue'
import LineIcon from '@/components/LineIcon.vue'
const { bigMode, setSize } = inject('reading')
</script>
<template>
  <main class="shell landing">
    <div class="page-heading"><h1>设置</h1></div>
    <section class="directory type-panel">
      <h2>字体大小</h2>
      <div class="sample">
        <span>阅读效果</span>
        <p>请核对药名和规格。</p>
      </div>
      <div class="size-choice" role="group" aria-label="字体大小">
        <button v-for="(option,i) in ['标准','大字']" :key="option" @click="setSize(!!i)" :aria-pressed="bigMode===!!i">
          <b :style="{fontSize:i?'1.35em':'1em'}">{{option}}</b>
          <LineIcon name="check" v-if="bigMode===!!i" :size="23"/>
        </button>
      </div>
      <p class="muted fs-small">字号会保存在这台设备上。</p>
    </section>
    <div class="directory">
      <router-link to="/dashboard" class="directory-row">
        <LineIcon name="chart" :size="29" class="badge"/>
        <div><h2>算法仪表盘</h2><p>评估结果与运行状态</p></div>
        <LineIcon name="next" :size="22"/>
      </router-link>
    </div>
  </main>
</template>
<style scoped>
.type-panel{padding:clamp(18px,4vw,34px);margin-bottom:22px}
h2{margin:0;color:var(--ink);font-size:var(--fs-h2)}
.sample{background:#f4f6ee;margin:22px 0;padding:22px;border-radius:14px}
.sample span{font-size:var(--fs-small);color:var(--text-secondary)}
.sample p{font-size:var(--fs-body);margin:10px 0 0;line-height:1.7}
.size-choice{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.size-choice button{border:2px solid var(--border-strong);border-radius:12px;min-height:68px;background:transparent;display:flex;align-items:center;justify-content:center;gap:10px}
.size-choice [aria-pressed=true]{background:var(--primary-light);color:var(--primary-strong);border-color:var(--primary)}
.type-panel>p{margin-bottom:0}
</style>
