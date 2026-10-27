<script setup>
/**
 * OCR 识别结果叠加层
 *
 * 用途：把 RapidOCR 识别到的文字框画回原图上，并标注置信度。
 *      目的是让「AI 到底看到了什么、有多确定」变成可见的东西，
 *      而不是只给一句「识别成功」。
 *
 * 数据来源：/api/drug/recognize 返回的 ocr.items[{ text, conf, box:[x,y] }]
 *          box 是四点坐标的第一个点（左上角），坐标为原图像素。
 */
import { computed, ref } from 'vue'

const props = defineProps({
  imageUrl: { type: String, default: '' },
  items: { type: Array, default: () => [] },
  /** 匹配成功的药品名（若命中，在图上高亮对应文本框） */
  matchedText: { type: String, default: '' },
})

const imgEl = ref(null)
const natural = ref({ w: 0, h: 0 })

function onLoad(e) {
  natural.value = { w: e.target.naturalWidth, h: e.target.naturalHeight }
}

/** 置信度分档：高(≥0.8) 中(≥0.6) 低 */
function tier(conf) {
  if (conf >= 0.8) return 'high'
  if (conf >= 0.6) return 'mid'
  return 'low'
}

/** 命中项：识别文本包含匹配药品名的关键片段 */
const hitIndex = computed(() => {
  if (!props.matchedText) return -1
  const key = props.matchedText.replace(/[（(].*$/, '').slice(0, 4)
  if (!key) return -1
  return props.items.findIndex((i) => i.text.includes(key) || key.includes(i.text.slice(0, 4)))
})

/** 把原图坐标换算成显示容器的百分比，随容器自适应缩放 */
function styleFor(item) {
  if (!natural.value.w || !item.box) return { display: 'none' }
  const [x, y] = item.box
  const left = (x / natural.value.w) * 100
  const top = (y / natural.value.h) * 100
  return { left: `${left}%`, top: `${top}%` }
}
</script>

<template>
  <div class="ocr-overlay">
    <div class="stage">
      <img ref="imgEl" :src="imageUrl" alt="识别原图" @load="onLoad" />
      <div
        v-for="(item, i) in items"
        :key="i"
        class="ocr-box"
        :class="[tier(item.conf), { hit: i === hitIndex }]"
        :style="styleFor(item)"
      >
        <span class="ocr-label">{{ item.text }}</span>
        <span class="ocr-conf">{{ (item.conf * 100).toFixed(0) }}%</span>
      </div>
    </div>

    <div class="legend">
      <span class="lg"><i class="dot high"></i>高置信 ≥80%</span>
      <span class="lg"><i class="dot mid"></i>中 60–80%</span>
      <span class="lg"><i class="dot low"></i>低 &lt;60%</span>
      <span class="lg" v-if="hitIndex >= 0"><i class="dot hit"></i>匹配命中</span>
      <span class="lg muted" style="margin-left: auto">
        共识别 {{ items.length }} 处文字
      </span>
    </div>
  </div>
</template>

<style scoped>
.ocr-overlay { margin-top: 6px; }

.stage {
  position: relative;
  display: inline-block;
  max-width: 100%;
  line-height: 0;
  border-radius: 12px;
  overflow: hidden;
  border: 2px solid var(--border);
}
.stage img { max-width: 100%; display: block; }

.ocr-box {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 1px 4px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.3;
  white-space: nowrap;
  transform: translateY(-2px);
  border: 2px solid transparent;
  backdrop-filter: blur(2px);
}
.ocr-label {
  background: rgba(255, 255, 255, 0.92);
  padding: 0 3px;
  border-radius: 3px;
  color: var(--text-heading);
  font-weight: 600;
}
.ocr-conf { color: #fff; font-weight: 700; padding: 0 3px; border-radius: 3px; }

.ocr-box.high { border-color: var(--safe); }
.ocr-box.high .ocr-conf { background: var(--safe); }
.ocr-box.mid { border-color: var(--warn); }
.ocr-box.mid .ocr-conf { background: var(--warn); }
.ocr-box.low { border-color: var(--danger); }
.ocr-box.low .ocr-conf { background: var(--danger); }

.ocr-box.hit {
  border-width: 3px;
  border-color: var(--primary-strong);
  box-shadow: 0 0 0 3px rgba(30, 95, 228, 0.28);
}
.ocr-box.hit .ocr-label { background: var(--primary); color: #fff; }

.legend {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  margin-top: 10px;
  font-size: var(--fs-small);
}
.lg { display: inline-flex; align-items: center; gap: 5px; }
.dot { width: 12px; height: 12px; border-radius: 3px; display: inline-block; }
.dot.high { background: var(--safe); }
.dot.mid { background: var(--warn); }
.dot.low { background: var(--danger); }
.dot.hit { background: var(--primary-strong); }
</style>
