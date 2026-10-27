<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { recognizeDrug, createPlan, getMetrics } from '@/api'
import { speak } from '@/utils/speech'
import { getCurrentElder } from '@/utils/elder'
import OcrOverlay from '@/components/OcrOverlay.vue'
import ScoreBars from '@/components/ScoreBars.vue'

const router = useRouter()
const imageUrl = ref('')
const loading = ref(false)
const result = ref(null)
const fileInput = ref(null)
const cameraInput = ref(null)
const adding = ref(false)
/** 后端真实阈值，从仪表盘接口读取，不在前端写死 */
const ocrConfThreshold = ref(0.45)
const matchThreshold = ref(57)

onMounted(async () => {
  try {
    const { data } = await getMetrics()
    ocrConfThreshold.value = data.runtime.ocr_conf_threshold
    matchThreshold.value = data.runtime.match_score_threshold
  } catch (e) {
    /* 读不到就用默认值，不影响识别 */
  }
})

function pickFile(e) {
  const file = e.target.files[0]
  if (!file) return
  imageUrl.value = URL.createObjectURL(file)
  result.value = null
  doRecognize(file)
}

async function doRecognize(file) {
  loading.value = true
  try {
    const { data } = await recognizeDrug(file)
    result.value = data
    if (data.success) {
      const d = data.drug
      speak(`这是${d.name}${d.brand ? '，' + d.brand : ''}，属于${d.category}。用法：${d.usage}。${d.timing}。注意：${d.elderly_notes}`)
    } else {
      speak('没有认出这个药。请对准药盒上的大字，光线充足再拍一次。')
    }
  } catch (e) {
    ElMessage.error('识别失败，请确认后端服务已启动')
  } finally {
    loading.value = false
  }
}

async function addToSchedule() {
  const d = result.value.drug
  adding.value = true
  try {
    const times = d.timing.includes('2次') || d.usage.includes('一日2次') ? ['08:00', '20:00'] : ['08:00']
    await createPlan({
      elder_id: getCurrentElder().user_id,   // 记到当前老人名下
      drug_id: d.id,
      drug_name: d.name + (d.brand ? `（${d.brand}）` : ''),
      dose: d.usage,
      time_points: times,
      note: d.elderly_notes,
    })
    ElMessage.success('已加入今日用药计划')
    speak('已经加入今日用药计划，到时间会提醒您')
    router.push('/schedule')
  } catch (e) {
    ElMessage.error('加入计划失败')
  } finally {
    adding.value = false
  }
}

function addToBox() {
  const box = JSON.parse(localStorage.getItem('elder_box') || '[]')
  const d = result.value.drug
  if (!box.find((b) => b.id === d.id)) {
    box.push({ id: d.id, name: d.name, brand: d.brand || '', category: d.category })
    localStorage.setItem('elder_box', JSON.stringify(box))
  }
  ElMessage.success('已加入我的药箱')
  speak('已加入我的药箱，可以去查药物冲突了')
}
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><Camera /></el-icon>
        拍照认药
      </div>
      <div class="tools">
        <el-button size="large" round @click="router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
      </div>
    </header>

    <div class="page-wrap">
      <div class="elder-card">
        <div class="elder-card-title">把药盒对准镜头，拍一张照片</div>
        <div class="drop-zone" @click="fileInput.click()">
          <div v-if="!imageUrl" class="dz-icon"><el-icon :size="64"><Camera /></el-icon></div>
          <img v-else :src="imageUrl" style="max-width: 100%; max-height: 340px; border-radius: 10px" />
          <p class="dz-hint">
            <el-icon v-if="loading" class="is-loading"><Loading /></el-icon>
            {{ loading ? '正在认药，请稍等…' : '点击此处选择照片（支持拍照）' }}
          </p>
        </div>
        <input ref="fileInput" type="file" accept="image/*" style="display: none" @change="pickFile" />
        <input ref="cameraInput" type="file" accept="image/*" capture="environment" style="display: none" @change="pickFile" />
      </div>

      <!-- AI 可视化：识别到的文字框叠加在原图上 -->
      <div v-if="result && result.ocr && result.ocr.items && result.ocr.items.length" class="elder-card">
        <div class="elder-card-title">
          <el-icon><View /></el-icon>
          AI 看到了哪些文字
        </div>
        <OcrOverlay
          :image-url="imageUrl"
          :items="result.ocr.items"
          :matched-text="result.drug ? result.drug.name : ''"
        />
        <p class="viz-note">
          共识别 {{ result.ocr.count }} 处文字，耗时 {{ result.ocr.latency_ms }} ms；
          置信度低于 {{ Math.round(ocrConfThreshold * 100) }}% 的文字已被自动过滤。
          <template v-if="result.best && result.best.matched_alias">
            最终由别名「<b>{{ result.best.matched_alias }}</b>」匹配到该药，得分 {{ result.best.score }}。
          </template>
        </p>
      </div>

      <!-- AI 可视化：候选药品与匹配得分 -->
      <div v-if="result && result.candidates && result.candidates.length" class="elder-card">
        <ScoreBars
          :candidates="result.candidates"
          :threshold="matchThreshold"
          :best-id="result.best ? result.best.drug_id : ''"
        />
      </div>

      <!-- 识别结果 -->
      <div v-if="result" class="elder-card">
        <div class="elder-card-title">
          认药结果
          <el-button v-if="result.success" type="warning" size="large" round class="speak-btn"
            @click="speak(result.drug.name + '。' + result.drug.usage + '。' + result.drug.elderly_notes)">
            <el-icon><Headset /></el-icon>
            再听一遍
          </el-button>
        </div>

        <el-alert v-if="!result.success" :title="result.message" type="warning" :closable="false" />

        <template v-if="result.success && result.drug">
          <div style="background: var(--primary-light); border-radius: 12px; padding: 18px">
            <h2 style="margin: 0 0 6px; font-size: var(--fs-h1); color: var(--primary)">
              {{ result.drug.name }}
              <span v-if="result.drug.brand" class="muted" style="font-size: var(--fs-h2)">（{{ result.drug.brand }}）</span>
            </h2>
            <span class="sev-tag sev-info">{{ result.drug.category }}</span>
          </div>

          <table class="info-table" style="margin-top: 16px">
            <tr><td class="k">怎么吃</td><td>{{ result.drug.usage }}</td></tr>
            <tr><td class="k">什么时候吃</td><td>{{ result.drug.timing }}</td></tr>
            <tr><td class="k">老人注意</td><td style="color: var(--warn)">{{ result.drug.elderly_notes }}</td></tr>
            <tr><td class="k">常见反应</td><td>{{ result.drug.common_effects }}</td></tr>
            <tr><td class="k">漏服怎么办</td><td>{{ result.drug.missed_dose }}</td></tr>
          </table>

          <div style="display: flex; gap: 14px; margin-top: 18px">
            <el-button type="danger" size="large" class="el-button--elder" style="flex: 1" :loading="adding" @click="addToSchedule">
              <el-icon><AlarmClock /></el-icon>
              加入用药提醒
            </el-button>
            <el-button type="success" size="large" class="el-button--elder" style="flex: 1" @click="addToBox">
              <el-icon><FirstAidKit /></el-icon>
              放入药箱
            </el-button>
          </div>
        </template>

        <p class="faint" style="font-size: var(--fs-small)">{{ result.disclaimer }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.viz-note {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  line-height: 1.8;
  margin: 12px 0 0;
}
</style>
