<script setup>
/**
 * 老人端结论卡 —— 大色块 + 大图标 + 一句大字结论
 *
 * 设计取舍：老年用户不读图表，靠颜色和形状识别。
 * 所以主视图只给「色块 + 大字」，需要细节时再展开下面的折叠区。
 */
const props = defineProps({
  /** safe / info / warning / severe / contraindicated */
  level: { type: String, default: 'safe' },
  /** 大字结论，一句话 */
  headline: { type: String, default: '' },
  /** 次要说明，可空 */
  detail: { type: String, default: '' },
  /** 大字模式下的播报文本 */
  speakText: { type: String, default: '' },
})

const LEVEL = {
  contraindicated: { label: '高风险', icon: 'CircleCloseFilled', tone: 'danger' },
  severe: { label: '有严重风险', icon: 'WarningFilled', tone: 'danger' },
  warning: { label: '要谨慎', icon: 'Warning', tone: 'warn' },
  info: { label: '注意事项', icon: 'InfoFilled', tone: 'info' },
  unknown: { label:'无法判断',icon:'QuestionFilled',tone:'unknown' },
  safe: { label: '未命中规则', icon: 'CircleCheckFilled', tone: 'safe' },
}

function meta(level) {
  return LEVEL[level] || LEVEL.info
}

function announce() {
  if (!props.speakText) return
  import('@/utils/speech').then((m) => m.speak(props.speakText))
}
</script>

<template>
  <div class="verdict" :class="'v-' + meta(level).tone">
    <div class="v-icon">
      <el-icon><component :is="meta(level).icon" /></el-icon>
    </div>
    <div class="v-body">
      <div class="v-headline">{{ headline }}</div>
      <div v-if="detail" class="v-detail">{{ detail }}</div>
    </div>
    <el-button v-if="speakText" class="v-speak" size="large" round @click="announce">
      <el-icon><Headset /></el-icon>
      播报
    </el-button>
  </div>
</template>

<style scoped>
.verdict {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 22px 24px;
  border-radius: 16px;
  border: 4px solid var(--v-border);
  background: var(--v-bg);
  flex-wrap: wrap;
}
.v-icon {
  font-size: 54px;
  line-height: 1;
  color: var(--v-border);
  flex-shrink: 0;
}
.v-body { flex: 1; min-width: 180px; }
.v-headline {
  font-size: var(--fs-h1);
  font-weight: 800;
  color: var(--v-text);
  letter-spacing: 1px;
}
.v-detail {
  font-size: var(--fs-body);
  color: var(--text-secondary);
  margin-top: 6px;
  line-height: 1.7;
}
.v-speak { flex-shrink: 0; }

/* 语义配色：色块必须够大够饱和，老人靠颜色识别 */
.v-danger { --v-border: var(--danger); --v-bg: var(--danger-light); --v-text: var(--danger-strong); }
.v-warn   { --v-border: var(--warn);    --v-bg: var(--warn-light);    --v-text: var(--warn-strong); }
.v-info   { --v-border: var(--info);    --v-bg: var(--info-light);    --v-text: var(--info-strong); }
.v-unknown{--v-border:#596576;--v-bg:#f4f6f8;--v-text:#364353}
.v-safe   { --v-border: var(--safe);    --v-bg: var(--safe-light);    --v-text: var(--safe-strong); }
</style>
