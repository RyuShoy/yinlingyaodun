<script setup>
import { ref, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { askQuestion } from '@/api'
import { speak, listenOnce } from '@/utils/speech'

const question = ref('')
const asking = ref(false)
const listening = ref(false)
const chatList = ref([
  { role: 'assistant', content: '您好，我是您的用药小助手。吃药上有不明白的，打字或按住下方麦克风问我，我都会念给您听。' },
])
const chatBox = ref(null)

const quickQuestions = [
  '降压药什么时候吃最好？',
  '漏服了药怎么办？',
  '感冒灵能和退烧药一起吃吗？',
  '吃华法林要注意什么？',
]

async function ask(q) {
  const text = (q || question.value).trim()
  if (!text) return
  question.value = ''
  chatList.value.push({ role: 'user', content: text })
  asking.value = true
  scrollToBottom()
  try {
    const history = chatList.value.slice(-6).map((c) => ({ role: c.role, content: c.content }))
    const { data } = await askQuestion(text, history)
    chatList.value.push({
      role: 'assistant',
      content: data.answer,
      sources: data.sources,
      mode: data.mode,
    })
    speak(data.answer.replace(/[#*【】]/g, ''))
  } catch (e) {
    chatList.value.push({ role: 'assistant', content: '网络开小差了，请稍后再问一次。' })
  } finally {
    asking.value = false
    scrollToBottom()
  }
}

function startListen() {
  if (listening.value) return
  listening.value = true
  listenOnce({
    onResult: (text) => {
      question.value = text
      ask(text)
    },
    onEnd: () => (listening.value = false),
    onError: (msg) => {
      listening.value = false
      ElMessage.warning(msg)
    },
  })
}

function scrollToBottom() {
  nextTick(() => {
    if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
  })
}
</script>

<template>
  <div style="display: flex; flex-direction: column; height: 100vh">
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><ChatDotRound /></el-icon>
        用药问答
      </div>
      <div class="tools">
        <el-button size="large" round @click="$router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
      </div>
    </header>

    <!-- 对话区 -->
    <div ref="chatBox" style="flex: 1; overflow-y: auto; padding: 16px; max-width: 900px; width: 100%; margin: 0 auto">
      <div v-for="(m, i) in chatList" :key="i" :style="{ display: 'flex', justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start', marginBottom: '14px' }">
        <div :style="{
          maxWidth: '82%',
          padding: '14px 18px',
          borderRadius: '16px',
          fontSize: 'var(--fs-body)',
          lineHeight: '1.7',
          whiteSpace: 'pre-wrap',
          background: m.role === 'user' ? 'var(--primary)' : 'var(--card-bg)',
          color: m.role === 'user' ? 'var(--text-on-primary)' : 'var(--text)',
          boxShadow: '0 2px 8px var(--shadow)',
        }">
          {{ m.content }}
          <!-- 来源引用：可溯源是抗幻觉的关键，做成可点开的高亮块 -->
          <div v-if="m.sources && m.sources.length" class="src-block">
            <div class="src-head">
              <el-icon><Collection /></el-icon>
              知识库来源（{{ m.sources.length }} 条命中）
            </div>
            <div class="src-list">
              <div v-for="(s, si) in m.sources" :key="si" class="src-item">
                <span class="src-idx">{{ si + 1 }}</span>
                <span class="src-name">{{ s.source }}</span>
                <span class="src-title">{{ s.title }}</span>
                <span class="src-score" :class="s.score >= 0.5 ? 'strong' : 'weak'">
                  相似度 {{ s.score.toFixed(3) }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div v-if="asking" class="muted" style="font-size: var(--fs-body); padding: 10px; display: flex; align-items: center; gap: 8px">
        <el-icon class="is-loading"><Loading /></el-icon>
        正在思考…
      </div>
    </div>

    <!-- 快捷问题 -->
    <div style="padding: 0 16px 8px; max-width: 900px; width: 100%; margin: 0 auto">
      <div style="display: flex; gap: 10px; flex-wrap: wrap">
        <el-button v-for="q in quickQuestions" :key="q" round size="large" style="font-size: var(--fs-small)" @click="ask(q)">{{ q }}</el-button>
      </div>
    </div>

    <!-- 输入区 -->
    <div style="padding: 12px 16px; background: var(--card-bg); border-top: 1px solid var(--border); max-width: 900px; width: 100%; margin: 0 auto">
      <div style="display: flex; gap: 10px">
        <el-input
          v-model="question"
          size="large"
          style="font-size: var(--fs-body)"
          placeholder="打字提问，或点右边麦克风说话"
          @keyup.enter="ask()"
        />
        <el-button size="large" :type="listening ? 'danger' : 'primary'" style="min-width: 60px" @click="startListen">
          <el-icon style="font-size: 22px" class="mic-pulse" :class="{ recording: listening }">
            <Microphone v-if="!listening" />
            <VideoPause v-else />
          </el-icon>
        </el-button>
        <el-button type="danger" size="large" class="el-button--elder" style="min-width: 90px" :loading="asking" @click="ask()">发送</el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mic-pulse.recording {
  animation: mic-blink 1s ease-in-out infinite;
}
@keyframes mic-blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}

/* ---- 来源引用块：证明答案有出处，抗幻觉 ---- */
.src-block {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 2px dashed var(--border-strong);
}
.src-head {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--fs-small);
  font-weight: 700;
  color: var(--info-strong);
  margin-bottom: 8px;
}
.src-list { display: flex; flex-direction: column; gap: 6px; }
.src-item {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: var(--fs-small);
  background: var(--info-light);
  border-left: 4px solid var(--info);
  border-radius: 8px;
  padding: 7px 10px;
}
.src-idx {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--info);
  color: #fff;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.src-name { font-weight: 700; color: var(--info-strong); }
.src-title { color: var(--text-secondary); }
.src-score { margin-left: auto; font-weight: 700; }
.src-score.strong { color: var(--safe-strong); }
.src-score.weak { color: var(--text-faint); }
</style>
