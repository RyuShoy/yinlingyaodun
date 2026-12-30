<script setup>
/**
 * 成分级冲突关系图（AI 可溯源可视化）
 *
 * 用途：把「药品 → 成分 → 规则」这条推理链画出来，让评委看到
 *      结论不是拍脑袋给的，而是成分命中规则推出来的。
 *      药名级黑名单做不到这一点，这是本项目的差异点。
 *
 * 数据来源：/api/interaction/check 返回的 conflicts[]，每项含
 *          drug_a / drug_b / match_a[] / match_b[] / rule_id / severity / mechanism
 */
import { computed } from 'vue'

const props = defineProps({
  conflicts: { type: Array, default: () => [] },
  /** 药箱里的全部药品名，用于画出未被命中的节点 */
  allDrugs: { type: Array, default: () => [] },
})

const SEV_LABEL = {
  contraindicated: '禁忌',
  severe: '严重风险',
  warning: '谨慎联用',
  info: '使用提示',
}

/** 只画真正命中的成分与规则，避免图太乱 */
const graph = computed(() => {
  const rows = []
  for (const c of props.conflicts) {
    if (c.type === 'duplicate_ingredient') {
      rows.push({
        id: c.rule_id,
        drugA: c.drug_a,
        drugB: c.drug_b || '（同成分多药）',
        ingA: [c.ingredient],
        ingB: [c.ingredient],
        shared: c.same_class ? '同类药物' : '成分重复',
        severity: c.severity,
        sevLabel: SEV_LABEL[c.severity] || c.severity,
        rule: c.rule_id,
        mechanism: c.mechanism,
      })
    } else {
      rows.push({
        id: c.rule_id + '|' + c.drug_a + c.drug_b,
        drugA: c.drug_a,
        drugB: c.drug_b,
        ingA: c.match_a || [],
        ingB: c.match_b || [],
        shared: false,
        severity: c.severity,
        sevLabel: SEV_LABEL[c.severity] || c.severity,
        rule: c.rule_id,
        mechanism: c.mechanism,
      })
    }
  }
  return rows
})

/** 被冲突涉及的药名集合（用于区分「安全药」） */
const involved = computed(() => {
  const s = new Set()
  for (const r of graph.value) {
    s.add(r.drugA)
    s.add(r.drugB)
  }
  for (const c of props.conflicts) for(const name of c.all_drugs || []) s.add(name)
  return s
})

const safeDrugs = computed(() => props.allDrugs.filter((d) => !involved.value.has(d)))
</script>

<template>
  <div class="relgraph">
    <div class="rg-title">
      <span class="rg-badge">匹配依据</span>
      药品 → 成分 → 规则
    </div>

    <div class="rg-legend">
      <span class="lg"><i class="bar sev-contraindicated"></i>禁忌</span>
      <span class="lg"><i class="bar sev-severe"></i>严重</span>
      <span class="lg"><i class="bar sev-warning"></i>谨慎</span>
      <span class="lg"><i class="bar sev-info"></i>提示</span>
    </div>

    <div v-for="r in graph" :key="r.id" class="rg-row" :class="'lvl-' + r.severity">
      <!-- 左药 -->
      <div class="node drug">
        <div class="node-name">{{ r.drugA }}</div>
      </div>

      <!-- 左成分 -->
      <div class="ings">
        <div v-for="(ing, i) in r.ingA" :key="i" class="node ing" :class="{ shared: r.shared }">
          {{ ing }}
        </div>
      </div>

      <!-- 中间：规则连线 + 严重度 -->
      <div class="link">
        <div class="line" :class="{ shared: r.shared }">
          <span class="mark">{{ r.shared || '相互作用' }}</span>
        </div>
        <div class="sev-tag" :class="'sev-' + r.severity">{{ r.sevLabel }}</div>
        <div class="rule-id">规则 {{ r.rule }}</div>
      </div>

      <!-- 右成分 -->
      <div class="ings">
        <div v-for="(ing, i) in r.ingB" :key="i" class="node ing" :class="{ shared: r.shared }">
          {{ ing }}
        </div>
      </div>

      <!-- 右药 -->
      <div class="node drug">
        <div class="node-name">{{ r.drugB }}</div>
      </div>
    </div>

    <div v-if="safeDrugs.length" class="rg-safe">
      <span class="safe-label">未命中当前规则 · </span>
      <span v-for="d in safeDrugs" :key="d" class="node safe">{{ d }}</span>
    </div>

    <p class="rg-note">
      结论由成分级规则引擎推出：先把每个药名映射到成分，再比对相互作用规则与重复成分规则，
      全过程本地运行、可逐条追溯到规则编号。
    </p>
  </div>
</template>

<style scoped>
.relgraph {
  margin-top: 18px;
  border: 2px dashed var(--border-strong);
  border-radius: 14px;
  padding: 16px;
  background: #fcfdfd;
}
.rg-title {
  font-size: var(--fs-body);
  font-weight: 700;
  color: var(--text-heading);
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}
.rg-badge {
  background: var(--info);
  color: #fff;
  font-size: var(--fs-small);
  padding: 2px 10px;
  border-radius: 999px;
}
.rg-legend { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 14px; font-size: var(--fs-small); }
.lg { display: inline-flex; align-items: center; gap: 5px; }
.bar { width: 18px; height: 8px; border-radius: 2px; display: inline-block; }
.bar.sev-contraindicated { background: var(--danger); }
.bar.sev-severe { background: var(--danger-border); }
.bar.sev-warning { background: var(--warn); }
.bar.sev-info { background: var(--info); }

.rg-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 8px;
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}
.node {
  border-radius: 10px;
  padding: 6px 12px;
  font-size: var(--fs-small);
  font-weight: 600;
  border: 2px solid var(--border-strong);
  background: #fff;
}
.node.drug { border-color: var(--primary); color: var(--primary-strong); font-size: var(--fs-body); }
.node.ing { border-color: var(--info); color: var(--info-strong); background: var(--info-light); }
.node.ing.shared { border-color: var(--danger); color: var(--danger-strong); background: var(--danger-light); }
.node.safe { border-color: var(--safe); color: var(--safe-strong); background: var(--safe-light); margin: 4px 6px 4px 0; display: inline-block; font-weight: 600; }

.ings { display: flex; flex-direction: column; gap: 4px; }
.link { display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 96px; }
.line { width: 100%; height: 3px; background: var(--border-strong); position: relative; border-radius: 2px; }
.line.shared { background: var(--danger); }
.mark { position: absolute; top: -9px; left: 50%; transform: translateX(-50%); font-size: 11px; background: #fcfdfd; padding: 0 4px; color: var(--text-secondary); white-space: nowrap; }
.rule-id { font-size: 11px; color: var(--text-faint); }

.sev-tag { padding: 2px 10px; border-radius: 6px; font-size: var(--fs-small); font-weight: 700; }
.sev-contraindicated { background: var(--danger-light); color: var(--danger); }
.sev-severe { background: var(--danger-light); color: var(--danger); }
.sev-warning { background: var(--warn-light); color: var(--warn); }
.sev-info { background: var(--info-light); color: var(--info); }

.rg-safe { margin-top: 12px; display: flex; flex-wrap: wrap; align-items: center; }
.safe-label { font-size: var(--fs-small); font-weight: 700; color: var(--safe-strong); margin-right: 6px; }
.rg-note { font-size: var(--fs-small); color: var(--text-secondary); margin: 12px 0 0; line-height: 1.7; }
</style>
