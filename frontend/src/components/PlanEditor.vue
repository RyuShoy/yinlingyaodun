<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { createPlan, getBox, searchDrugs, notifyError } from '@/api'
import { getCurrentElder } from '@/utils/elder'
import { ElMessage } from 'element-plus'
import { speak } from '@/utils/speech'

const props = defineProps({ elder:Object, initial:Object })
const emit = defineEmits(['saved','close'])
const drugs = ref([]), query = ref(''), drug = ref(null), times = ref([])
const dose = ref(''), spec = ref(''), custom = ref(''), snapshot = ref(null)
const checked = ref(false), busy = ref(false), error = ref(''), reading = ref(false)
const options = computed(() => [...new Set(['08:00','12:00','18:00','20:00',...times.value,...(props.initial?.suggested||[])])].sort())
const warnings = computed(() => snapshot.value ? [...snapshot.value.check.details,...snapshot.value.notices] : [])
const ready = computed(() => drug.value && spec.value.trim() && dose.value.trim() && times.value.length &&
  snapshot.value && !snapshot.value.check.unknown_ids.length && checked.value && !custom.value)
watch([times,dose,spec,custom], () => checked.value=false, { deep:true })
async function search(){
  try { drugs.value = (await searchDrugs(query.value)).data.drugs }
  catch(e){ error.value=notifyError(e) }
}
let sequence=0
async function select(d) {
  const request=++sequence
  drug.value = d
  checked.value = false
  snapshot.value = null
  error.value = ''
  reading.value = true
  try {
    const {data}=await getBox(props.elder.user_id,d.id)
    if(request===sequence) snapshot.value=data
  }
  catch(e){ if(request===sequence) error.value=notifyError(e) }
  finally { if(request===sequence) reading.value=false }
}
function toggle(t){
  if(times.value.includes(t)) times.value = times.value.filter(v => v!==t)
  else times.value.push(t)
}
function addTime(){
  const t=custom.value
  if(t && !times.value.includes(t)) times.value.push(t)
  custom.value=''
}
async function save(){
  if(!ready.value || busy.value || getCurrentElder().user_id!==props.elder.user_id) return
  busy.value=true
  try {
    await createPlan({ elder_id:props.elder.user_id, drug_id:drug.value.id, dose:dose.value,
      spec:spec.value, time_points:times.value, confirmed:checked.value, reviewed:warnings.value,
      replace_id:props.initial?.plan_id || null })
    ElMessage.success('每日提醒已保存，药箱已同步')
    speak('已保存提醒。请保持应用运行。')
    emit('saved')
  } catch(e){
    await select(drug.value)
    error.value=notifyError(e)
  } finally { busy.value=false }
}
onMounted(() => props.initial ? select(props.initial) : search())
</script>
<template>
  <el-dialog :model-value="true" @close="emit('close')" width="640px" top="4vh"
    :close-on-click-modal="false" :title="elder.name + ' · 每日用药提醒'">
    <template v-if="!drug">
      <div class="actions">
        <el-input v-model="query" placeholder="输入药名或品牌" @keyup.enter="search" clearable style="flex:1" size="large"/>
        <el-button type="primary" size="large" @click="search">搜索</el-button>
      </div>
      <div class="choices">
        <button v-for="d in drugs" :key="d.id" @click="select(d)">{{ d.name }} {{ d.brand }}</button>
        <p v-if="!drugs.length">没有匹配的药品，请核对名称。</p>
      </div>
    </template>
    <template v-else>
      <div class="plan-name">{{drug.name}} {{drug.brand}}
        <el-button v-if="!initial" link type="primary" @click="drug=null;dose='';spec='';times=[];custom=''">重新选择</el-button>
      </div>
      <p>请照药盒与个人医嘱填写。仅适合每天固定时间、每次剂量相同的安排。</p>
      <label>药盒规格<el-input size="large" v-model="spec" placeholder="请写明含量和单位" maxlength="80"/></label>
      <label>每次剂量<el-input size="large" v-model="dose" placeholder="按医嘱填写，包含单位" maxlength="80"/></label>
      <p class="notice" v-if="initial?.suggested">家属建议 {{initial.suggested.join('、')}}。请逐项按医嘱核实后自行选择。</p>
      <p><b>每日提醒时间</b> · 可多选，今天已过的时段从明天起提醒</p>
      <div class="actions">
        <el-button v-for="t in options" :key="t" :aria-pressed="times.includes(t)" :type="times.includes(t)?'primary':'default'" @click="toggle(t)" size="large">{{ t }}</el-button>
      </div>
      <div class="actions">
        <input type="time" aria-label="自定义时间" v-model="custom"/>
        <el-button @click="addTime" :disabled="!custom" size="large">添加时间</el-button>
      </div>
      <p><b>{{times.length ? '已选 '+times.length+' 次 · '+[...times].sort().join('、'):'尚未选择时间'}}</b></p>
      <p v-if="reading">正在核对药箱和档案…</p>
      <section v-if="snapshot" class="notice" :class="{caution:warnings.length}">
        <b>{{ snapshot.check.summary }}</b>
        <p v-for="w in warnings" :key="w">{{w}}</p>
        <div>本地规则待药师审核。请勿据此自行改变用药。</div>
      </section>
      <label class="confirm"><input type="checkbox" v-model="checked" :disabled="!snapshot"/>
        我已核对本人、药名、规格、剂量与时间{{warnings.length ? '，并与医生或药师确认了相关提示':''}}</label>
    </template>
    <p role="alert" v-if="error">{{error}} <el-button v-if="drug" @click="select(drug)">重新核对</el-button></p>
    <template #footer>
      <el-button size="large" @click="emit('close')">取消</el-button>
      <el-button size="large" type="primary" :loading="busy" :disabled="!ready" @click="save">保存提醒</el-button>
    </template>
  </el-dialog>
</template>
<style scoped>
.plan-name{color:var(--primary-strong);font-weight:700;font-size:var(--fs-h2)}
.choices{max-height:42vh;overflow:auto;margin:1rem 0}
.choices button{padding:15px 8px;text-align:left;width:100%;border:none;border-bottom:1px solid var(--border);background:white;color:var(--text-heading);font:inherit;cursor:pointer}
.choices button:hover{background:var(--primary-light)}
label{display:block;margin-top:12px}
input[type=time]{padding:8px;font:inherit;border:1px solid var(--border-strong);border-radius:10px}
</style>
