<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { familySummary } from '@/api'
import { speak } from '@/utils/speech'

const router = useRouter()
const code = ref(localStorage.getItem('elder_family_code') || '')
const summary = ref(null)
const loading = ref(false)
const loadError = ref(false)

async function load() {
  if (!code.value.trim()) {
    ElMessage.warning('请输入6位绑定码')
    return
  }
  loading.value = true
  summary.value = null
  loadError.value = false
  try {
    const { data } = await familySummary(code.value.trim())
    summary.value = data
    localStorage.setItem('elder_family_code', code.value.trim())
    const alertText = data.alerts.length
      ? `注意：${data.alerts.join('。')}`
      : `${data.elder_name}今天的药都按时吃了，依从率百分之${data.adherence}，请放心。`
    speak(alertText)
  } catch (e) {
    if (e.response && e.response.status === 404) ElMessage.error('绑定码无效')
    else {
      loadError.value = true
      ElMessage.error('查询失败，请确认后端服务已启动')
    }
  } finally {
    loading.value = false
  }
}

function useDemo() {
  code.value = '668866'
  load()
}

const stateInfo = {
  taken: { text: '已服用', cls: 'tl-taken', icon: 'CircleCheckFilled' },
  due: { text: '已超时', cls: 'tl-due', icon: 'BellFilled' },
  upcoming: { text: '待服用', cls: 'tl-upcoming', icon: 'Clock' },
}
</script>

<template>
  <div>
    <header class="top-bar" style="background: var(--teal-strong)">
      <div class="title">
        <el-icon style="font-size: 30px"><User /></el-icon>
        家属守护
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
        <div class="elder-card-title">远程查看老人今日服药情况</div>
        <p class="muted" style="font-size: var(--fs-body); margin: 0 0 14px">
          老人端「今日用药」页会显示绑定码，输入即可绑定，随时查看服药进度和漏服提醒。
        </p>
        <div style="display: flex; gap: 12px">
          <el-input v-model="code" size="large" placeholder="输入6位绑定码" maxlength="6" style="font-size: var(--fs-h2); letter-spacing: 6px" />
          <el-button type="success" size="large" class="el-button--elder" :loading="loading" @click="load">查看</el-button>
        </div>
        <el-button link type="info" style="font-size: var(--fs-small); margin-top: 10px" @click="useDemo">使用演示绑定码 668866</el-button>
      </div>

      <div class="elder-card" v-if="loadError">
        <el-empty description="暂时连不上服务，请稍后重试">
          <el-button type="primary" size="large" round @click="load">
            <el-icon><RefreshRight /></el-icon>
            重新加载
          </el-button>
        </el-empty>
      </div>

      <template v-if="summary">
        <!-- 概览 -->
        <div class="elder-card" style="text-align: center">
          <div class="elder-card-title" style="justify-content: center">{{ summary.elder_name }} · {{ summary.date }}</div>
          <el-progress type="circle" :percentage="summary.adherence" :width="140" :stroke-width="14"
            :color="summary.adherence === 100 ? 'var(--safe)' : 'var(--warn)'">
            <span style="font-size: var(--fs-h2); font-weight: 700">{{ summary.taken }}/{{ summary.total }}</span>
          </el-progress>
          <p style="font-size: var(--fs-body); margin: 12px 0 0">今日依从率 {{ summary.adherence }}%</p>
        </div>

        <!-- 漏服提醒 -->
        <div v-if="summary.alerts.length" class="elder-card" style="border: 2px solid var(--danger)">
          <div class="elder-card-title" style="color: var(--danger)">
            <el-icon><BellFilled /></el-icon>
            漏服提醒（{{ summary.alerts.length }}）
          </div>
          <div v-for="(a, i) in summary.alerts" :key="i" style="font-size: var(--fs-body); padding: 8px 0; color: var(--danger)">{{ a }}</div>
          <el-button type="danger" size="large" round style="margin-top: 10px" @click="speak(summary.alerts.join('。'))">
            <el-icon><Headset /></el-icon>
            播报提醒
          </el-button>
        </div>
        <div v-else class="elder-card" style="border: 2px solid var(--safe); text-align: center">
          <div style="font-size: var(--fs-h2); color: var(--safe-strong); font-weight: 700; display: flex; align-items: center; justify-content: center; gap: 8px">
            <el-icon style="font-size: 26px"><CircleCheckFilled /></el-icon>
            今天所有药物均按时服用，老人很棒！
          </div>
        </div>

        <!-- 明细 -->
        <div class="elder-card">
          <div class="elder-card-title">今日服药明细</div>
          <div v-for="(item, idx) in summary.timeline" :key="idx"
            style="display: flex; align-items: center; gap: 14px; padding: 12px 8px; border-bottom: 1px solid #f0f0f0">
            <b style="font-size: var(--fs-body); min-width: 60px">{{ item.time_point }}</b>
            <span style="flex: 1; font-size: var(--fs-body)">{{ item.drug_name }}</span>
            <span :class="stateInfo[item.state].cls" style="font-size: var(--fs-small); display: inline-flex; align-items: center; gap: 4px">
              <el-icon><component :is="stateInfo[item.state].icon" /></el-icon>
              {{ item.taken ? '已服用' : stateInfo[item.state].text }}
            </span>
          </div>
          <p class="faint" style="font-size: var(--fs-small)">{{ summary.disclaimer }}</p>
        </div>
      </template>
    </div>
  </div>
</template>
