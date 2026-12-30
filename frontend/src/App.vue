<script setup>
import { ref, computed, watch, provide, onMounted, onUnmounted } from 'vue'
import LineIcon from '@/components/LineIcon.vue'
import ShieldMark from '@/components/ShieldMark.vue'
import { tabs } from '@/router'
import { speak } from '@/utils/speech'

import api from '@/api'
import { useRouter, useRoute } from 'vue-router'
import { getCurrentElder, setCurrentElder, signedIn } from '@/utils/elder'
const router=useRouter(), route=useRoute()
const remote=window.familyOnly, online=window.onlineMode
const pending=ref([]), offline=ref(false)
let previous=new Set(), timer
async function refresh(){
  if(remote || !signedIn()) return
  try{
    const {data}=await api.get('/reminders',{timeout:8000})
    offline.value=false
    pending.value=data.events
    if(data.events.some(t=>!previous.has(t.id)) && route.path!=='/family') speak('有用药记录待核对，请查看今日安排。')
    previous=new Set(data.events.map(t=>t.id))
  }catch{offline.value=true}
}
async function openEvent(t){
  if(t.user_id!==getCurrentElder().user_id){
    try{ await setCurrentElder(t) }catch{ offline.value=true; return }
    location.assign('/schedule')
  }else router.push('/schedule')
}
onUnmounted(()=>{clearInterval(timer);window.removeEventListener('focus',refresh);window.removeEventListener('plans-changed',refresh)})
const bigMode = ref(localStorage.getItem('elder_big_mode') === '1')
function setSize(big) {
  bigMode.value = big
  document.documentElement.classList.toggle('big-mode',big)
  localStorage.setItem('elder_big_mode',big ? '1':'0')
}
provide('reading', { bigMode,setSize })
const screen=ref(null)
watch(()=>route.fullPath,()=>screen.value?.scrollTo(0,0),{flush:'post'})
const parent = computed(() => tabs[route.meta.tab] || tabs[0])
const nested = computed(() => route.path !== parent.value.path)
const now = ref(new Date())
let dayTimer
const calendar = computed(() => new Intl.DateTimeFormat('zh-CN',{
  month:'long',day:'numeric',weekday:'long'
}).format(now.value).replace('星期','  星期'))
onUnmounted(()=>clearInterval(dayTimer))

onMounted(() => {
  if(!remote && signedIn()){
    refresh()
    timer=setInterval(refresh,15000)
    window.addEventListener('focus',refresh)
    window.addEventListener('plans-changed',refresh)
  }
  dayTimer=setInterval(()=>now.value=new Date(), 30000)
  if (bigMode.value) document.documentElement.classList.add('big-mode')
})
</script>

<template>
  <div id="app-root">
    <header class="mast">
      <div class="shell mast-row" v-if="!nested || remote">
        <div class="wordmark">
          <ShieldMark/>
          银龄药盾
        </div>
        <button v-if="remote" class="quiet" @click="setSize(!bigMode)">{{bigMode?'标准字号':'大字模式'}}</button>
        <time v-else><LineIcon name="date" :size="21"/>{{calendar}}</time>
      </div>
      <div class="shell mast-row subhead" v-else>
        <router-link :to="parent.path" class="quiet" :aria-label="'返回'+parent.label"><LineIcon name="back" :size="22"/>{{parent.label}}</router-link>
        <h1>{{route.meta.title}}</h1>
      </div>
    </header>
    <div class="screen" ref="screen">
    <div class="shell announcements">
      <div v-if="offline" class="notice caution" role="alert">暂时无法连接提醒服务，请核实用药安排。</div>
      <div v-if="!remote && pending.length && route.path!=='/family'" class="notice caution actions" role="status">
        有记录待核对
        <el-button v-for="t in pending" :key="t.id" size="large" @click="openEvent(t)">{{t.name}} · {{t.time}} {{t.family?'家属提醒':''}} ›</el-button>
      </div>
      <div v-if="online && (route.path==='/chat' || (route.path==='/photo' && route.query.mode==='leaflet'))" class="notice caution">
        已开启在线增强，问题、对话或说明书文本会提交给外部模型。请勿输入身份信息。
      </div>
    </div>
    <router-view />
    </div>
    <nav v-if="!remote" class="main-tabs" aria-label="主导航">
      <div class="shell">
        <router-link v-for="tab in tabs" :key="tab.path" :to="tab.path"
          :class="{ selected:parent.path===tab.path }" :aria-current="parent.path===tab.path?'page':undefined">
          <LineIcon :name="tab.icon" :size="29"/>
          <span>{{tab.label}}</span>
        </router-link>
      </div>
    </nav>
  </div>
</template>
