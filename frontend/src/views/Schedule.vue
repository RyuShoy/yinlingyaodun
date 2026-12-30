<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api, { todaySchedule, checkin, deletePlan, notifyError } from '@/api'
import { speak } from '@/utils/speech'
import { states, getCurrentElder } from '@/utils/elder'
import PlanEditor from '@/components/PlanEditor.vue'

const router=useRouter(), elder=getCurrentElder()
const schedule=ref(null), error=ref(''), editor=ref(false), initial=ref(null), busy=ref(false)
const due = computed(() => schedule.value?.timeline.filter(t=>t.state==='due') || [])
const headline = computed(() => {
  const s=schedule.value
  if (!s) return ''
  if (due.value.length) return due.value.length+' 次到点待确认'
  if (s.timeline.some(t=>t.state==='review')) return '旧计划待核对'
  if (!s.total) return '今天暂无提醒'
  if (s.taken===s.total) return '今日已全部打卡'
  return '今日已确认服用 '+s.taken+' 次'
})
const input=ref(null), scanned=ref(null), scanning=ref(false)
async function scan(e){
  const photo=e.target.files[0]
  if(!photo||scanning.value) return
  e.target.value=''
  scanning.value=true
  scanned.value=null
  try{
    const fd=new FormData()
    fd.append('file',photo)
    scanned.value=(await api.post('/drug/prescription',fd)).data.drugs
  }catch(e){ElMessage.error(notifyError(e))}
  finally{scanning.value=false}
}
let generation=0, timer
async function refresh(){
  const current=++generation
  try {
    const {data}=await todaySchedule(elder.user_id)
    if (current!==generation) return
    schedule.value=data
    error.value=''
  } catch(e){ if (current===generation) error.value=notifyError(e) }
}
function open(item) {
  initial.value = item ? {id:item.drug_id, name:item.drug_name, plan_id:item.plan_id} : null
  editor.value=true
}
function reviewDraft(){
  const d=schedule.value.draft
  initial.value={id:d.drug_id,name:d.name,suggested:d.times,ref:d.ref}
  editor.value=true
}
async function discard(ref){
  try{ await api.delete('/elders/'+elder.user_id+'/draft/'+ref) }
  catch(e){ElMessage.error(notifyError(e))}
  refresh()
}
function saved(){
  editor.value=false
  if(scanned.value && initial.value) scanned.value=scanned.value.filter(d=>d.id!==initial.value.id)
  if(initial.value?.ref) discard(initial.value.ref)
  else refresh()
}
async function record(item,status){
  if(busy.value) return
  const day=schedule.value.date
  const label = status==='taken' ? '确认已服用' : '确认漏服'
  if(status!=='later'){
    try {
      await ElMessageBox.confirm(elder.name+' · '+day+' '+item.time_point+' '+item.drug_name+'，'+label+'？只记录实际情况。','核对记录',{confirmButtonText:label,cancelButtonText:'取消'})
    } catch { return }
  }
  busy.value=true
  try {
    await checkin({elder_id:elder.user_id,plan_id:item.plan_id,dose_date:day,time_point:item.time_point,status})
    const msg=status==='later'?'将在 10 分钟后提醒核对':'已记录 · '+label
    ElMessage.success(msg)
    speak(msg)
  } catch(e){ ElMessage.error(notifyError(e)) }
  finally{ busy.value=false;refresh() }
}
async function remove(item){
  try{
    await ElMessageBox.confirm('删除「'+item.drug_name+'」此计划的所有提醒时段？保留打卡记录与药箱条目。','删除计划',{confirmButtonText:'删除计划',cancelButtonText:'取消'})
  } catch{return}
  try{ await deletePlan(item.plan_id,elder.user_id);refresh() }
  catch(e){ElMessage.error(notifyError(e))}
}
function announce(){
  speak(elder.name+'，'+headline.value+'。'+schedule.value.timeline.map(t=>t.time_point+' '+t.drug_name+'，'+states[t.state]).join('。'))
}
onMounted(()=>{refresh();timer=setInterval(refresh,15000);window.addEventListener('focus',refresh)})
onUnmounted(()=>{clearInterval(timer);window.removeEventListener('focus',refresh)})
</script>
<template>

  <main class="page-wrap">
    <div class="elder-card">
      <div class="actions between">
        <button class="who" @click="router.push('/elders')">{{elder.name}} · 切换档案 ›</button>
        <el-button size="large" type="primary" @click="open()">＋ 手动加药</el-button>
      </div>
      <p role="alert" v-if="error">{{error}} <el-button @click="refresh">重试</el-button></p>
      <div v-else-if="schedule" class="overview" :class="{empty:!schedule.total}">
        <el-progress v-if="schedule.total" type="circle" :percentage="schedule.adherence ?? 0" :width="125" :stroke-width="12" :color="schedule.adherence===100?'var(--safe)':'var(--primary)'">
          <strong>{{schedule.taken}} / {{schedule.total}}</strong>
        </el-progress>
        <div>
          <small>{{schedule.date}} · 打卡进度</small>
          <h2>{{headline}}</h2>
          <el-button size="large" round @click="announce"><el-icon><Headset/></el-icon> 播报安排</el-button>
        </div>
      </div>
      <p class="muted fs-small">请保持程序运行。到点提醒仅供核对，未打卡不代表漏服。请勿自行补服。</p>
    </div>
    <section v-if="schedule?.draft && !error" class="elder-card">
      <div class="elder-card-title">家属的时间建议 · 尚未生效</div>
      <p>{{schedule.draft.name}} · {{schedule.draft.times.join('、')}}</p>
      <div class="actions">
        <el-button type="primary" size="large" @click="reviewDraft">按医嘱核对</el-button>
        <el-button size="large" @click="discard(schedule.draft.ref)">忽略建议</el-button>
      </div>
    </section>
    <section v-if="schedule && !error" class="elder-card">
      <div class="elder-card-title">每日安排</div>
      <el-empty v-if="!schedule.timeline.length" description="还没有提醒计划">
        <el-button type="primary" size="large" round @click="router.push('/photo')">拍照认药</el-button>
      </el-empty>
      <article v-for="t in schedule.timeline" :key="t.plan_id+t.time_point" :class="t.state">
        <div class="actions between">
          <b>{{t.time_point}} · {{t.drug_name}}</b>
          <strong>{{states[t.state]}}</strong>
        </div>
        <p v-if="t.spec">{{t.spec}} · 每次 {{t.dose}}</p>
        <p v-if="t.state==='review'">旧版安排尚未核对，已暂停自动提醒。请按原医嘱核对全部时段。</p>
        <p v-if="t.state==='missed'">请联系医生或药师核对后续安排。</p>
        <div class="actions">
          <template v-if="['due','later'].includes(t.state)">
            <el-button type="success" size="large" @click="record(t,'taken')" :disabled="busy">已服用</el-button>
            <el-button v-if="t.state==='due'" size="large" @click="record(t,'later')">10 分钟后提醒</el-button>
            <el-button size="large" @click="record(t,'missed')">记录漏服</el-button>
          </template>
          <el-button v-if="t.state==='review'" size="large" type="primary" @click="open(t)">重新核对计划</el-button>
          <el-button size="large" text type="danger" @click="remove(t)">删除计划</el-button>
        </div>
      </article>
    </section>
    <section class="elder-card">
      <div class="elder-card-title">从处方照片找药名</div>
      <p class="muted">请遮住姓名和证件信息。仅在本机匹配完整药名或品牌，可能遗漏或误认。请逐项核对原件。</p>
      <input hidden ref="input" type="file" accept="image/jpeg,image/png,image/webp" @change="scan"/>
      <el-button size="large" @click="input.click()" :loading="scanning">选择处方照片</el-button>
      <p v-if="scanned && !scanned.length">没有更多候选，请对照原处方手动查漏。</p>
      <div class="actions" v-for="d in scanned" :key="d.id">
        {{d.name}} {{d.brand}}
        <el-button @click="initial=d;editor=true" size="large" type="primary">核对并设置</el-button>
      </div>
    </section>
    <PlanEditor v-if="editor" :elder="elder" :initial="initial" @close="editor=false" @saved="saved"/>
  </main>
</template>
<style scoped>
.who{font:inherit;color:var(--primary-strong);border:none;background:none;font-weight:700;cursor:pointer;padding:8px 0}
.overview{display:flex;align-items:center;justify-content:center;gap:24px;flex-wrap:wrap;margin:22px 0}
.overview.empty{justify-content:flex-start;padding:16px 20px;border-radius:14px;background:#f1f6f0}
.overview h2{font-size:var(--fs-h1);margin:6px 0 14px}
.overview strong{font-size:var(--fs-h2)}
article{padding:16px;border-left:5px solid var(--border-strong);background:#f7f9fb;margin:12px 0;border-radius:12px}
article strong{font-size:var(--fs-small)}
article p{margin:6px 0}
article.due,article.missed,article.review{background:var(--warn-light);border-color:var(--warn);color:var(--warn-strong)}
article.taken{background:var(--safe-light);border-color:var(--safe);color:var(--safe-strong)}
</style>
