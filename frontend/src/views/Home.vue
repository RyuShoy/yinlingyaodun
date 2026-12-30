<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { getCurrentElder } from '@/utils/elder'
import { speak } from '@/utils/speech'
import { todaySchedule } from '@/api'
import LineIcon from '@/components/LineIcon.vue'
import ShieldMark from '@/components/ShieldMark.vue'
import Artwork from '@/components/Artwork.vue'

const elder = getCurrentElder()
const hour = ref(new Date().getHours())
const greeting = computed(()=>hour.value < 5 ? '您好' : hour.value < 12 ? '早上好' : hour.value < 14 ? '中午好' : hour.value < 18 ? '下午好' : '晚上好')
const note = ref('')
async function refresh(){
  hour.value=new Date().getHours()
  if(!elder.user_id) return
  try{
    const {data}=await todaySchedule(elder.user_id)
    note.value=[data.timeline.some(t=>t.state==='review') && '旧计划待核对，暂未开启提醒', data.draft && '有新的家属时间建议'].filter(Boolean).join('。')
  } catch { note.value='' }
}
let timer
onMounted(()=>{refresh();timer=setInterval(refresh,20000)})
onUnmounted(()=>clearInterval(timer))
function readPage(){
  speak(greeting.value+'，'+elder.name+'。'+note.value+'。拍照助手，可以认药盒、读说明书。用药问答，可以打字提问。请点下方的我的，登录或查看个人档案和今日用药。')
}
</script>

<template>
  <main class="shell landing">
    <div class="page-heading">
      <h1>{{greeting}}，{{elder.name}}</h1>
      <button class="quiet" @click="readPage"><LineIcon name="listen" :size="24"/>朗读</button>
    </div>
    <router-link v-if="note" to="/schedule" class="note-link">{{note}}<LineIcon name="next" :size="18"/></router-link>
    <div class="features">
      <router-link class="feature capture" to="/photo">
        <div class="feature-copy">
          <h2>拍照助手</h2>
          <p>拍照认药，读说明书</p>
          <span class="cta">去拍照<LineIcon name="arrow" :size="24"/></span>
        </div>
        <Artwork scene="photo"/>
      </router-link>
      <router-link class="feature ask" to="/chat">
        <div class="feature-copy">
          <h2>用药问答</h2>
          <p>打字查询用药知识</p>
          <span class="cta">去提问<LineIcon name="arrow" :size="24"/></span>
        </div>
        <Artwork scene="ask"/>
      </router-link>
    </div>
    <p class="footnote"><ShieldMark :size="20"/>仅供用药参考，具体用药请遵医嘱</p>
  </main>
</template>

<style scoped>
.note-link{display:flex;align-items:center;justify-content:space-between;gap:10px;color:var(--warn-strong);font-size:var(--fs-small);padding:12px 18px;background:var(--warn-light);margin:0 0 16px;border-radius:12px}
.features{display:grid;gap:clamp(16px,2.6vh,28px)}
.feature{border-radius:26px;position:relative;isolation:isolate;overflow:hidden;display:flex;align-items:center;min-height:clamp(218px,28vh,282px);padding:28px 6%;box-sizing:border-box;color:var(--ink)}
.capture{background:#d9eee5;--accent:#0b6252}
.ask{background:#fceccd;color:#533823;--accent:#88441f}
.art{width:46%;height:95%;position:absolute;right:3.8%;top:2%;z-index:-1;transition:transform .24s ease}
.feature h2{font-size:calc(var(--fs-h1) * 1.27);line-height:1.24;letter-spacing:.04em;margin:0;font-weight:750}
.feature p{margin:10px 0 0;font-size:var(--fs-body);color:var(--accent);font-weight:500;line-height:1.55}
.cta{display:inline-flex;align-items:center;justify-content:center;gap:22px;padding:0 23px;min-height:52px;margin-top:clamp(20px,3.4vh,34px);background:var(--accent);color:#fff;font-weight:650;font-size:var(--fs-body);border-radius:14px}
.ask .cta{color:var(--accent);background:transparent;box-shadow:inset 0 0 0 2px var(--accent)}
.feature-copy{max-width:56%}
@media(hover:hover){
  .feature:hover .art{transform:translateY(-4px) scale(1.025)}
  .feature:hover .cta{background:#06483d;color:white}
  .ask:hover .cta{background:var(--accent)}
}
@media(max-height:820px) and (min-width:651px){
  .feature{padding-block:18px;min-height:clamp(178px,26dvh,210px)}
  .feature h2{font-size:calc(var(--fs-h1) * 1.15)}
  .cta{margin-top:16px}
  .footnote{margin-top:18px}
}
@media(max-width:650px){
  .feature{min-height:clamp(187px,26vh,235px);padding:24px 5.5%;border-radius:20px}
  .feature h2{font-size:var(--fs-h1)}
  .feature p{font-size:var(--fs-small);margin:8px 0 0;text-wrap:balance}
  .feature-copy{max-width:60%}
  .art{width:46%;right:.5%;top:10%;height:83%}
  .cta{min-height:46px;margin-top:22px;padding:0 16px;gap:13px;font-size:var(--elder-font);border-radius:12px}
}
@media(max-width:510px){
  .art{top:auto;bottom:5%;right:1%;width:48%;height:49%}
  .feature-copy{max-width:100%}
  .feature p{max-width:100%}
  .cta{margin-top:34px}
}
@media(max-width:350px){
  .art{height:43%;bottom:5%;width:42%}
  .feature h2{font-size:var(--fs-h2)}
}
</style>
