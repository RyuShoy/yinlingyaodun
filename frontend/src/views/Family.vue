<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import api, { notifyError } from '@/api'
import { states } from '@/utils/elder'
import { speak } from '@/utils/speech'

const code=ref(''), summary=ref(null), error=ref(''), loading=ref(false)
const remote=window.familyOnly
const selected=ref(''), times=ref([]), at=ref(''), submitted=ref(false)
async function propose(){
  if(!selected.value || !times.value.length || at.value) return
  try{
    await api.post('/family/draft',{token,drug_id:selected.value,time_points:times.value})
    submitted.value=true
    ElMessage.success('建议已送达，需本人核对后保存')
  }catch(e){ElMessage.error(notifyError(e))}
}
let timer, token=''
function close(){
  token=''
  selected.value='';times.value=[];at.value='';submitted.value=false
  code.value=''
  summary.value=null
  error.value=''
}
async function load(){
  if(loading.value) return
  loading.value=true
  try{
    if(!token){
      if(!/^[0-9]{8}$/.test(code.value)) {error.value='请填写 8 位授权码';return}
      token=(await api.post('/family/claim',{code:code.value})).data.token
      code.value=''
    }
    const grant=token
    const {data}=await api.post('/family/summary',{token})
    if(grant===token) summary.value=data
    error.value=''
  } catch(e){
    if(e.response?.status===403) close()
    summary.value=null
    error.value=notifyError(e)
  } finally { loading.value=false }
}
async function nudge(){
  try {
    await api.post('/family/nudge',{token})
    ElMessage.success('已提交提醒，请等待对方确认')
  } catch(e){ElMessage.error(notifyError(e))}
}
onMounted(()=>{timer=setInterval(()=>{if(token)load()},20000)})
onUnmounted(()=>{clearInterval(timer);close()})
</script>
<template>

  <main class="page-wrap">
    <h1 v-if="remote" class="page-heading">家属守护</h1>
    <section v-if="!summary" class="elder-card">
      <div class="elder-card-title">查看家人的打卡情况</div>
      <p>请在老人设备的「老人档案」中选择对应老人，点击「授权家属查看」。一次性授权码 10 分钟内有效。</p>
      <p class="muted fs-small">仅本页面保留授权，离开或刷新后需重新授权。{{remote?'':'手机查看需另行启用 HTTPS 家属入口。'}}</p>
      <div class="actions">
        <el-input v-model="code" inputmode="numeric" maxlength="8" placeholder="请输入 8 位授权码" size="large" @keyup.enter="load" style="flex:1" v-if="!loading && !token"/>
        <el-button type="primary" size="large" @click="load" :loading="loading">{{token?'重试':'查看'}}</el-button>
        <el-button v-if="token" size="large" @click="close">退出查看</el-button>
      </div>
      <p role="alert" v-if="error">{{error}}</p>
    </section>
    <template v-else>
      <section class="elder-card">
        <div class="actions between">
          <b>{{summary.elder_name}} · {{summary.date}}</b>
          <el-button @click="close" size="large">退出查看</el-button>
        </div>
        <h2>{{summary.total ? '已确认服用 '+summary.taken+' / '+summary.total+' 次' : '今天暂无已核对的提醒'}}</h2>
        <p>打卡仅代表本人记录，未确认不代表漏服。请先询问本人，勿据此安排补服。</p>
        <div v-if="summary.alerts.length" class="notice caution">
          <p v-for="a in summary.alerts" :key="a">{{a}}</p>
          <div class="actions">
            <el-button @click="speak(summary.alerts.join('。'))" size="large">播报提示</el-button>
            <el-button v-if="summary.timeline.some(t=>t.state==='due')" size="large" type="primary" @click="nudge">提醒本人核对</el-button>
          </div>
        </div>
        <div class="actions between" v-for="(item,i) in summary.timeline" :key="i">
          <span>{{item.time_point}} · {{item.drug_name}}</span><b>{{states[item.state]}}</b>
        </div>
        <p class="muted fs-small">每 20 秒刷新一次 · 家属不能直接更改计划或打卡</p>
      </section>
      <details class="elder-card">
        <summary><b>帮家人拟一份提醒时间</b></summary>
        <p>仅转录已有医嘱。本人需在「今日用药」里重新核对药品、剂量和时间后才能保存。</p>
        <select v-model="selected" aria-label="药品" @change="times=[];submitted=false">
          <option value="">选择药品</option>
          <option v-for="d in summary.catalog" :value="d.id" :key="d.id">{{d.name}}</option>
        </select>
        <div class="actions">
          <input type="time" v-model="at" aria-label="拟定时间"/>
          <el-button size="large" @click="times.push(at);at='';submitted=false" :disabled="!at||times.includes(at)||times.length>=12">添加时段</el-button>
        </div>
        <div class="actions">
          <el-button v-for="t in times" :key="t" @click="times=times.filter(x=>x!==t)">{{t}} ×</el-button>
        </div>
        <el-button type="primary" size="large" :disabled="submitted||!selected||!times.length||!!at" @click="propose">{{submitted?'已发送建议':'发送时间建议'}}</el-button>
      </details>
      <section class="elder-card">
        <div class="elder-card-title">近七天本人记录</div>
        <div class="day" v-for="day in summary.week" :key="day.date">
          <b>{{day.date.slice(5)}}</b><span>服用 {{day.taken}} 次</span><span>漏服 {{day.missed}} 次</span>
        </div>
        <p class="muted fs-small">含已删除计划的打卡，未记录的时段不计入漏服。</p>
      </section>
    </template>
  </main>
</template>
<style scoped>
select,input{font:inherit;width:100%;box-sizing:border-box;padding:10px;background:white;border:1px solid var(--border-strong);border-radius:10px}
.day{display:grid;grid-template-columns:1fr 1.4fr 1.4fr;padding:12px 0;border-bottom:1px solid var(--border);font-size:var(--fs-small)}
h2{color:var(--teal-strong);font-size:var(--fs-h1)}
</style>
