<script setup>
/**
 * 候选匹配得分条
 *
 * 用途：把药品匹配引擎的候选与得分画出来，让「Top-1 是怎么选出来的」
 *      变得可见——识别置信度不再是一个黑盒数字。
 *
 * 数据来源：/api/drug/recognize 返回的 candidates[{ drug_name, score, ... }]
 */
const props = defineProps({
  candidates: { type: Array, default: () => [] },
  /** 命中阈值（来自后端 MATCH_SCORE_THRESHOLD，默认 57） */
  threshold: { type: Number, default: 57 },
  /** 已确认的药品 id，用于高亮 */
  bestId: { type: String, default: '' },
})

function tier(score) {
  if (score >= 90) return 'high'
  if (score >= 57) return 'mid'
  return 'low'
}

function pct(score) {
  return Math.max(2, Math.min(100, score))
}
</script>

<template>
  <div v-if="candidates.length" class="scorebars">
    <div class="sb-title">
      <span class="sb-badge">匹配引擎</span>
      候选药品与得分
    </div>

    <div v-for="(c, i) in candidates" :key="c.drug_id || i" class="sb-row" :class="{ best: c.drug_id === bestId }">
      <div class="sb-name">
        {{ c.drug_name || c.name }}
        <span v-if="c.drug_id === bestId" class="sb-hit">首位候选</span>
      </div>
      <div class="sb-track">
        <div class="sb-fill" :class="tier(c.score)" :style="{ width: pct(c.score) + '%' }"></div>
        <div class="sb-threshold" :style="{ left: pct(threshold) + '%' }" title="命中阈值"></div>
      </div>
      <div class="sb-score" :class="tier(c.score)">{{ c.score }}</div>
    </div>

    <p class="sb-note">
      首位至少 {{threshold}} 分，且需领先第二位至少 5 分。候选仍需对照实物核实。
      精确命中 100 分，模糊匹配按相似度折算（上限 80 分）。
    </p>
  </div>
</template>

<style scoped>
.scorebars {
  margin-top: 16px;
  border: 2px dashed var(--border-strong);
  border-radius: 14px;
  padding: 14px 16px;
  background: #fcfdfd;
}
.sb-title {
  font-size: var(--fs-body);
  font-weight: 700;
  color: var(--text-heading);
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}
.sb-badge { background: var(--info); color: #fff; font-size: var(--fs-small); padding: 2px 10px; border-radius: 999px; }

.sb-row { display: flex; align-items: center; gap: 12px; padding: 7px 0; }
.sb-row.best .sb-name { color: var(--primary-strong); }
.sb-name { width: 190px; font-size: var(--fs-small); font-weight: 600; flex-shrink: 0; }
.sb-hit { background: var(--primary); color: #fff; font-size: 11px; padding: 1px 6px; border-radius: 4px; margin-left: 5px; }

.sb-track {
  flex: 1;
  height: 16px;
  background: var(--border);
  border-radius: 8px;
  position: relative;
  overflow: hidden;
}
.sb-fill { height: 100%; border-radius: 8px; transition: width 0.35s ease; }
.sb-fill.high { background: var(--safe); }
.sb-fill.mid { background: var(--warn); }
.sb-fill.low { background: var(--text-faint); }
.sb-threshold { position: absolute; top: -2px; bottom: -2px; width: 2px; background: var(--primary-strong); opacity: 0.7; }

.sb-score { width: 44px; text-align: right; font-weight: 800; font-size: var(--fs-small); }
.sb-score.high { color: var(--safe-strong); }
.sb-score.mid { color: var(--warn); }
.sb-score.low { color: var(--text-faint); }

.sb-note { font-size: var(--fs-small); color: var(--text-secondary); margin: 10px 0 0; line-height: 1.7; }
</style>
