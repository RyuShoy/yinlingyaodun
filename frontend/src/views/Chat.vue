<script setup>
import { ref, nextTick, onBeforeUnmount } from 'vue'
import { askQuestion } from '@/api'
import { speak, stopSpeak } from '@/utils/speech'
import Artwork from '@/components/Artwork.vue'
import LineIcon from '@/components/LineIcon.vue'

const question=ref('')
const waiting=ref(false)
const entries=ref([])
const error=ref('')
const input=ref(null)
const recent=ref(null)
const suggestions=['药品开封后怎样保存？','看说明书要注意哪些地方？','漏服了药怎么办？','吃华法林要注意什么？']
let active=true
onBeforeUnmount(()=>{active=false;stopSpeak()})

async function ask(value){
  const text=value.trim()
  if(!text || waiting.value)return
  stopSpeak()
  const history=entries.value.slice(-2).flatMap(entry=>[
    {role:'user',content:entry.question},{role:'assistant',content:entry.answer}
  ])
  question.value=''
  error.value=''
  waiting.value=true
  try{
    const {data}=await askQuestion(text,history)
    if(!active)return
    entries.value.push({question:text,...data})
    await nextTick()
    recent.value?.firstElementChild?.scrollIntoView({block:'start'})
    speak(data.answer.replace(/[#*【】]/g,''))
  }catch{
    question.value=text
    error.value='暂时无法获取回答，问题已保留，请稍后重试。'
  }finally{ waiting.value=false }
}
function onEnter(e){
  if(e.isComposing || e.keyCode===229 || e.shiftKey) return
  e.preventDefault()
  ask(question.value)
}
function reset(){
  entries.value=[]
  error.value=''
  question.value=''
  stopSpeak()
  input.value?.focus()
}
</script>
<template>
  <main class="page-wrap questions">
    <section class="directory">
      <div class="ask-heading">
        <h2>{{entries.length ? '继续提问' : '想问什么？'}}</h2>
        <Artwork v-if="!entries.length" scene="ask"/>
        <button v-else :disabled="waiting" class="quiet" @click="reset">清空对话</button>
      </div>
      <form @submit.prevent="ask(question)">
        <textarea v-model="question" ref="input" rows="3" maxlength="600" aria-label="输入用药问题"
          placeholder="例如，药品开封后怎么保存？" :disabled="waiting" @keydown.enter="onEnter"></textarea>
        <div class="send-row">
          <span>请勿填写个人信息</span>
          <button type="submit" :disabled="waiting||!question.trim()">{{waiting?'查询中…':'提问'}} <LineIcon name="arrow" :size="22"/></button>
        </div>
      </form>
      <p v-if="error" role="alert">{{error}}</p>
    </section>
    <p v-if="waiting" role="status">正在查找相关资料…</p>
    <section v-if="entries.length" ref="recent" aria-label="问答记录">
      <article class="answer" v-for="(m,i) in [...entries].reverse()" :key="entries.length-i">
        <div class="question">{{m.question}}</div>
        <p>{{m.answer}}</p>
        <div class="actions between">
          <details v-if="m.sources?.length">
            <summary>参考资料（{{m.sources.length}}）</summary>
            <div v-for="(s,index) in m.sources" :key="index">{{s.source}} · {{s.title}}</div>
          </details>
          <button class="quiet" @click="speak(m.answer)"><LineIcon name="listen" :size="22"/>朗读回答</button>
        </div>
      </article>
    </section>
    <section v-else class="frequent">
      <h2>常见问题</h2>
      <div class="directory">
        <button v-for="s in suggestions" :key="s" class="topic" :disabled="waiting" @click="ask(s)">
          {{s}}<LineIcon name="next" :size="20"/>
        </button>
      </div>
    </section>
    <p class="footnote">回答仅供参考，涉及个人用药请咨询医生或药师。</p>
  </main>
</template>
<style scoped>
.questions>.directory,.answer{padding:clamp(17px,3vw,30px)}
.ask-heading,.send-row,.topic{display:flex;align-items:center;justify-content:space-between;gap:14px}
.ask-heading{margin-bottom:18px}
.ask-heading svg{width:145px;margin:-11px 0}
h2{font-size:var(--fs-h2);color:var(--ink);margin:0}
.ask-heading h2{font-size:var(--fs-h1)}
textarea{display:block;width:100%;box-sizing:border-box;padding:16px 18px;border:1.5px solid #94b5a7;color:var(--text);font-size:var(--fs-body);line-height:1.6;border-radius:14px;background:#f9fbf9;resize:vertical;min-height:105px}
textarea::placeholder{color:#5e7069}
.send-row{margin-top:16px;font-size:var(--fs-small);color:var(--text-secondary)}
.send-row button{display:flex;align-items:center;justify-content:center;gap:10px;border:none;background:var(--primary);color:white;min-height:48px;padding:10px 22px;border-radius:12px;font-size:var(--elder-font);font-weight:bold;white-space:nowrap}
.send-row button:disabled{background:#dbe6e0;color:#52665c}
.frequent{margin-top:26px}
.frequent h2{margin:0 0 14px}
.topic{padding:17px 24px;background:none;border:0;width:100%;text-align:left;font-size:var(--fs-body)}
.topic:hover{background:#eef6f0}
.topic+.topic{border-top:1px solid var(--border)}
.answer{background:white;margin-top:20px;border-radius:18px;border:1px solid var(--border);overflow-wrap:anywhere}
.answer p{white-space:pre-wrap;line-height:1.85;font-size:var(--fs-body)}
.answer .actions{margin-bottom:0}
.question{font-weight:700;color:var(--primary-strong);font-size:var(--fs-h2)}
details{font-size:var(--fs-small);color:var(--text-secondary)}
@media(max-width:550px){
  .ask-heading h2{font-size:var(--fs-h2)}
  .ask-heading svg{width:78px}
  .topic{padding:16px}
  .send-row button{padding:10px 15px}
}
</style>
