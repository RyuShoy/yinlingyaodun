<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api, { todaySchedule, getBox, notifyError } from '@/api'
import { getCurrentElder, getAccount, accountChanged } from '@/utils/elder'
import LineIcon from '@/components/LineIcon.vue'
import Artwork from '@/components/Artwork.vue'

const elder = getCurrentElder()
const username = getAccount()
const busy = ref(false)
async function logout(){
  try{
    await ElMessageBox.confirm('退出后将回到游客首页，本账号的用药提醒也会暂停。','退出登录？',
      {confirmButtonText:'确认退出',cancelButtonText:'取消'})
  } catch { return }
  busy.value=true
  try{
    await api.post('/auth/logout')
    accountChanged('/')
  }catch(e){
    busy.value=false
    ElMessage.error(notifyError(e))
  }
}
const today = ref(null)
const box = ref(null)
const scheduleHint = computed(()=>{
  const s=today.value
  if (!username) return '登录后接收用药提醒'
  if (!s) return '查看提醒和打卡记录'
  if (s.timeline.some(t=>t.state==='review')) return '旧计划待核对'
  if (s.draft) return '有新的家属时间建议'
  if (!s.total) return s.timeline.length ? '明日起提醒' : '今天暂无用药安排'
  return '已确认服用 '+s.taken+' / '+s.total+' 次'
})
const stockHint = computed(()=>{
  const b=box.value
  return !b?.drugs.length ? '管理药品与库存' :
    b.drugs.length+' 种药品'+(b.notices.length?' · '+b.notices.length+' 条库存提示':' · 查看用药提示')
})
let timer
async function refresh(){
  try{ today.value=(await todaySchedule(elder.user_id)).data }catch{ today.value=null }
}
onMounted(async()=>{
  if(!username) return
  refresh()
  timer=setInterval(refresh,15000)
  try{ box.value=(await getBox(elder.user_id)).data }catch{ box.value=null }
})
onUnmounted(()=>clearInterval(timer))
</script>

<template>
  <main class="shell landing">
    <div class="page-heading">
      <h1>我的</h1>
      <button v-if="username" class="quiet" :disabled="busy" @click="logout">退出登录</button>
    </div>
    <section v-if="!username" class="profile guest">
      <div>
        <h2>游客</h2>
        <p>登录后保存记录</p>
        <div class="entry">
          <router-link to="/login">账号登录</router-link>
          <router-link to="/register">注册账号</router-link>
        </div>
      </div>
      <Artwork scene="bag"/>
    </section>
    <router-link v-else to="/elders" class="profile">
      <div>
        <span>账号 · {{username}}</span>
        <h2>{{elder.name}}</h2>
        <strong>老人档案 <LineIcon name="next" :size="20"/></strong>
      </div>
      <Artwork scene="bag"/>
    </router-link>
    <div class="directory">
      <router-link v-if="!username" class="directory-row" to="/elders">
        <LineIcon class="badge" name="me" :size="29"/>
        <div><h2>老人档案</h2><p>登录后创建或切换档案</p></div>
        <LineIcon name="next" :size="22"/>
      </router-link>
      <router-link class="directory-row" to="/box">
        <LineIcon class="badge" name="box" :size="29"/>
        <div><h2>我的药箱</h2><p>{{stockHint}}</p></div>
        <LineIcon name="next" :size="22"/>
      </router-link>
      <router-link class="directory-row" to="/schedule">
        <LineIcon class="badge honey" name="schedule" :size="29"/>
        <div><h2>今日用药</h2><p>{{scheduleHint}}</p></div>
        <LineIcon name="next" :size="22"/>
      </router-link>
      <router-link class="directory-row" to="/family">
        <LineIcon class="badge" name="family" :size="29"/>
        <div><h2>家属守护</h2><p>凭授权码查看记录</p></div>
        <LineIcon name="next" :size="22"/>
      </router-link>
    </div>
  </main>
</template>

<style scoped>
.profile{display:flex;align-items:center;justify-content:space-between;gap:14px;background:#d9eee5;border-radius:22px;margin-bottom:22px;padding:20px 5%;min-height:144px;color:var(--primary-strong);overflow-wrap:anywhere}
.profile span{font-size:var(--fs-small)}
.profile h2{font-size:var(--fs-h1);margin:5px 0 16px;color:var(--ink)}
.profile strong{display:inline-flex;align-items:center;gap:10px;background:white;padding:11px 16px;border-radius:12px;font-size:var(--elder-font)}
.profile svg.art{width:40%;max-height:165px}
.profile:hover strong{color:white;background:var(--primary)}
.guest h2{margin:0}
.guest p{font-size:var(--elder-font);margin:2px 0 18px}
.entry{display:flex;flex-wrap:wrap;gap:12px}
.entry a{background:white;color:var(--primary-strong);font-size:var(--elder-font);font-weight:700;padding:11px 20px;border-radius:12px}
.entry a:first-child{background:var(--primary);color:white}
.entry a:hover{color:white;background:var(--primary-strong)}
@media(min-width:606px){
 .guest+.directory .directory-row{padding-block:14px}
 .profile.guest{min-height:135px;padding-block:16px}
 .guest svg.art{max-height:146px}
}
@media(max-height:768px) and (max-width:605px){
 .guest+.directory .directory-row p{display:none}
 .guest+.directory .directory-row h2{margin:0}
}
@media(max-width:605px){
 .profile.guest{position:relative}
 .profile.guest svg.art{position:absolute;width:29%;right:5%;top:10px;max-height:77px}
 .guest p{font-size:var(--fs-small);margin:0 0 14px}
 .profile.guest h2{margin-bottom:2px}
 .guest .entry{gap:8px}
 .entry a{padding:10px 12px}
 .landing .directory-row{min-height:52px;padding-block:12px}
}
@media(max-width:530px){
 .profile{min-height:125px;gap:0;padding-block:14px;margin-bottom:16px}
 .profile h2{margin:2px 0 10px}
 .profile strong{padding:10px;gap:1px}
 .profile svg.art{width:43%}
}
</style>
