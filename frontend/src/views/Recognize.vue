<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api, { changeBox, notifyError, getMetrics } from '@/api'
import { speak } from '@/utils/speech'

import PlanEditor from '@/components/PlanEditor.vue'
import OcrOverlay from '@/components/OcrOverlay.vue'
import ScoreBars from '@/components/ScoreBars.vue'

const router = useRouter()
const props=defineProps({ imageUrl:String, photo:Object, result:Object, elder:Object })
const confirmed=ref(false), editing=ref(false)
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

async function addToBox(){
  try{
    const {data}=await changeBox(props.elder.user_id,props.result.drug.id,'add')
    ElMessage.success('已放入'+props.elder.name+'的药箱')
    speak(data.check.summary)
    router.push('/box')
  }catch(e){ElMessage.error(notifyError(e))}
}
async function remember(){
  const fd=new FormData()
  fd.append('file',props.photo)
  try{
    await api.post('/elders/'+props.elder.user_id+'/samples/'+props.result.drug.id,fd)
    ElMessage.success('已更新本人的包装参考')
  }catch(e){ElMessage.error(notifyError(e))}
}
</script>

<template>
  <div>
      <!-- 识别结果 -->
      <div v-if="result" class="elder-card">
        <div class="elder-card-title">
          候选药品
          <el-button v-if="result.success" type="warning" size="large" round class="speak-btn"
            @click="speak('请核对药盒。候选药名为'+result.drug.name)">
            <el-icon><Headset /></el-icon>
            朗读药名
          </el-button>
        </div>

        <el-alert v-if="!result.success" :title="result.message" type="warning" :closable="false" />

        <el-button v-if="!result.success" size="large" @click="router.push('/box')">{{elder.user_id?'前往药箱手动查找':'登录后前往药箱查找'}}</el-button>
        <template v-if="result.success && result.drug">
          <div style="background: var(--primary-light); border-radius: 12px; padding: 18px">
            <h2 style="margin: 0 0 6px; font-size: var(--fs-h1); color: var(--primary)">
              {{ result.drug.name }}
              <span v-if="result.drug.brand" class="muted" style="font-size: var(--fs-h2)">（{{ result.drug.brand }}）</span>
            </h2>
            <span class="sev-tag sev-info">{{ result.drug.category }}</span>
          </div>

          <p>成分 · {{result.drug.ingredients.join('、')}}</p>
          <div v-if="!elder.user_id" class="notice">
            请对照药盒核实药名、品牌、剂型和规格。如需保存或设置提醒，请先登录再选择这张照片。
            <router-link class="quiet" to="/login">去登录 ›</router-link>
          </div>
          <template v-else>
          <label class="confirm"><input type="checkbox" v-model="confirmed"/>我已对照手中药盒，核实药名、品牌、剂型和规格</label>
          <div class="actions">
            <el-button type="primary" size="large" :disabled="!confirmed" @click="editing=true">设置用药提醒</el-button>
            <el-button size="large" :disabled="!confirmed" @click="addToBox">放入药箱</el-button>
          </div>
          <details v-if="confirmed">
            <summary>保存为个人包装参考</summary>
            <p>本机仅保存外观特征及检测到的条码。同药仅保留最新一份，可在老人档案中清除。</p>
            <el-button @click="remember" size="large">确认保存参考</el-button>
          </details>
          <PlanEditor v-if="editing" :elder="elder" :initial="result.drug" @close="editing=false" @saved="editing=false;router.push('/schedule')"/>
          </template>
        </template>
        <div class="notice" v-if="result.packaging && (result.packaging.samples || result.packaging.codes.length)">
          <b>包装核对 · {{result.packaging.samples}} 份个人参考</b>
          <div>条码 {{result.packaging.codes.join('、') || '未读到'}} · {{result.packaging.barcode.join('、') || '无匹配参考'}}</div>
          <div>外观相似的包装 · {{result.packaging.visual.join('、') || '未匹配'}}</div>
          <small>相似包装和个人条码仅供核对，不能证明药品身份或真伪。</small>
        </div>
        <p class="faint" style="font-size: var(--fs-small)">{{ result.disclaimer }}</p>
      </div>
      <details class="elder-card"><summary>查看识别文字和候选得分</summary>
      <div v-if="result && result.ocr && result.ocr.items && result.ocr.items.length" class="evidence">
        <div class="elder-card-title">
          <el-icon><View /></el-icon>
          照片中的文字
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
      <div v-if="result && result.candidates && result.candidates.length" class="evidence">
        <ScoreBars
          :candidates="result.candidates"
          :threshold="matchThreshold"
          :best-id="result.best ? result.best.drug_id : ''"
        />
      </div>


    </details>
  </div>
</template>

<style scoped>
.evidence{margin:18px 0}
.viz-note {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  line-height: 1.8;
  margin: 12px 0 0;
}
</style>
