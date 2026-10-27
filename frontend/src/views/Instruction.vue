<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { parseInstruction } from '@/api'
import { speak } from '@/utils/speech'

const router = useRouter()
const imageUrl = ref('')
const loading = ref(false)
const result = ref(null)
const fileInput = ref(null)

function pickFile(e) {
  const file = e.target.files[0]
  if (!file) return
  imageUrl.value = URL.createObjectURL(file)
  result.value = null
  doParse(file)
}

async function doParse(file) {
  loading.value = true
  try {
    const { data } = await parseInstruction(file)
    result.value = data
    if (data.success) {
      const p = data.parsed
      speak(`说明书解读：${p.elderly_summary}`)
    } else {
      speak(data.message)
    }
  } catch (e) {
    ElMessage.error('解析失败，请确认后端服务已启动')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><Reading /></el-icon>
        说明书解读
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
        <div class="elder-card-title">拍一张药品说明书，帮您读成大白话</div>
        <div class="drop-zone drop-zone--info" @click="fileInput.click()">
          <div v-if="!imageUrl" class="dz-icon" style="color: var(--info)"><el-icon :size="64"><Reading /></el-icon></div>
          <img v-else :src="imageUrl" style="max-width: 100%; max-height: 300px; border-radius: 10px" />
          <p class="dz-hint">
            <el-icon v-if="loading" class="is-loading"><Loading /></el-icon>
            {{ loading ? '正在解读，请稍等…' : '点击选择说明书照片' }}
          </p>
        </div>
        <input ref="fileInput" type="file" accept="image/*" style="display: none" @change="pickFile" />
      </div>

      <div v-if="result" class="elder-card">
        <div class="elder-card-title">
          解读结果
          <span v-if="result.success" class="sev-tag sev-info">
            {{ result.parsed.source === 'llm+regex' ? 'AI大模型解读' : '智能解析' }}
          </span>
        </div>

        <el-alert v-if="!result.success" :title="result.message" type="warning" :closable="false" />

        <template v-if="result.success">
          <!-- 适老化语音摘要 -->
          <div style="background: var(--info-light); border-radius: 12px; padding: 18px; font-size: var(--fs-body); line-height: 1.8; display: flex; align-items: flex-start; gap: 10px">
            <el-icon style="font-size: 24px; color: var(--info); flex-shrink: 0"><Headset /></el-icon>
            <div style="flex: 1">{{ result.parsed.elderly_summary }}</div>
            <el-button type="primary" size="large" round @click="speak(result.parsed.elderly_summary)">再听一遍</el-button>
          </div>

          <!-- 卡片化要点：每张卡一个要点 + 图标 + 可单独朗读，替掉原来的表格 -->
          <div class="card-grid">
            <div v-if="result.parsed.drug_name" class="pc pc-name">
              <div class="pc-icon"><el-icon><FirstAidKit /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">药品名称</div>
                <div class="pc-value big">{{ result.parsed.drug_name }}</div>
              </div>
            </div>

            <div v-if="result.parsed.ingredients && result.parsed.ingredients.length" class="pc">
              <div class="pc-icon"><el-icon><Grid /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">主要成分</div>
                <div class="pc-value">{{ result.parsed.ingredients.join('、') }}</div>
              </div>
            </div>

            <div v-if="result.parsed.usage" class="pc pc-key">
              <div class="pc-icon"><el-icon><Clock /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">每次吃多少</div>
                <div class="pc-value big">{{ result.parsed.usage }}</div>
              </div>
              <el-button class="pc-speak" circle size="large" @click="speak('用法用量：' + result.parsed.usage)">
                <el-icon><Headset /></el-icon>
              </el-button>
            </div>

            <div v-if="result.parsed.timing" class="pc">
              <div class="pc-icon"><el-icon><AlarmClock /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">什么时候吃</div>
                <div class="pc-value">{{ result.parsed.timing }}</div>
              </div>
            </div>

            <div v-if="result.parsed.contraindications && result.parsed.contraindications.length" class="pc pc-danger">
              <div class="pc-icon"><el-icon><WarningFilled /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">这些情况不能用</div>
                <ul class="pc-list">
                  <li v-for="(c, i) in result.parsed.contraindications" :key="i">{{ c }}</li>
                </ul>
              </div>
              <el-button class="pc-speak" circle size="large"
                @click="speak('不能用的情况：' + result.parsed.contraindications.join('；'))">
                <el-icon><Headset /></el-icon>
              </el-button>
            </div>

            <div v-if="result.parsed.adverse_effects" class="pc pc-warn">
              <div class="pc-icon"><el-icon><InfoFilled /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">可能出现的不舒服</div>
                <div class="pc-value">{{ result.parsed.adverse_effects }}</div>
              </div>
            </div>
          </div>

          <!-- 解读来源：证明是「从原文提取」而不是凭空生成 -->
          <div class="src-trace">
            <el-icon><Document /></el-icon>
            解读方式：<b>{{ result.parsed.source === 'llm+regex' ? '大模型结构化提取' : '正则规则提取（离线降级）' }}</b>
            <span v-if="result.parsed.raw_text_chars">，原文共识别 {{ result.parsed.raw_text_chars }} 字</span>
          </div>

          <p class="faint" style="font-size: var(--fs-small)">{{ result.disclaimer }}</p>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.drop-zone--info { border-color: var(--info); }
.drop-zone--info:hover { background: var(--info-light); }

/* ---- 卡片化要点：一卡一要点，图标 + 大字，可单独朗读 ---- */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
  margin-top: 16px;
}
.pc {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 18px;
  border-radius: 14px;
  border-left: 8px solid var(--border-strong);
  background: var(--bg);
}
.pc-icon {
  font-size: 30px;
  line-height: 1;
  color: var(--text-secondary);
  flex-shrink: 0;
}
.pc-body { flex: 1; min-width: 0; }
.pc-label {
  font-size: var(--fs-small);
  font-weight: 700;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.pc-value { font-size: var(--fs-body); color: var(--text); line-height: 1.75; }
.pc-value.big { font-size: var(--fs-h2); font-weight: 800; }
.pc-speak { flex-shrink: 0; align-self: center; }
.pc-list { margin: 0; padding-left: 20px; font-size: var(--fs-body); line-height: 1.9; }

/* 语义分色：用法最醒目，禁忌最危险 */
.pc-name  { border-left-color: var(--primary); background: var(--primary-light); }
.pc-name .pc-icon, .pc-name .pc-value { color: var(--primary-strong); }
.pc-key   { border-left-color: var(--primary); }
.pc-key .pc-value { color: var(--primary-strong); }
.pc-danger { border-left-color: var(--danger); background: var(--danger-light); }
.pc-danger .pc-icon, .pc-danger .pc-value, .pc-danger .pc-list { color: var(--danger-strong); }
.pc-warn  { border-left-color: var(--warn); background: var(--warn-light); }
.pc-warn .pc-icon, .pc-warn .pc-value { color: var(--warn-strong); }

.src-trace {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 16px;
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--info-light);
  border-left: 4px solid var(--info);
  font-size: var(--fs-small);
  color: var(--info-strong);
}
</style>
