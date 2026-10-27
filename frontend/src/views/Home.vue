<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { todaySchedule } from '@/api'
import { speak } from '@/utils/speech'
import ShieldMark from '@/components/ShieldMark.vue'
import { getCurrentElder } from '@/utils/elder'

const router = useRouter()
const route = useRoute()
const today = ref(null)
const currentElder = ref(getCurrentElder())

const menus = [
  { key: 'recognize', icon: 'Camera', title: '拍照认药', desc: '拍药盒，告诉您是什么药、怎么吃', color: 'var(--primary)' },
  { key: 'instruction', icon: 'Reading', title: '读说明书', desc: '拍说明书，变成大字语音讲解', color: 'var(--info)' },
  { key: 'box', icon: 'FirstAidKit', title: '我的药箱', desc: '多种药一起吃，先查冲突', color: 'var(--safe)' },
  { key: 'schedule', icon: 'AlarmClock', title: '今日用药', desc: '今天该吃什么药，按时打卡', color: 'var(--warn)' },
  { key: 'chat', icon: 'ChatDotRound', title: '用药问答', desc: '不明白随时问，语音也行', color: 'var(--purple)' },
  { key: 'family', icon: 'User', title: '家属守护', desc: '子女远程看爸妈吃药情况', color: 'var(--teal)' },
]

function go(key) {
  speak(menus.find((m) => m.key === key).title)
  router.push(`/${key}`)
}

onMounted(async () => {
  currentElder.value = getCurrentElder()
  if (route.query.auto === '1') {
    speak('欢迎使用银龄药盾。我可以帮您认药、读说明书、检查药物冲突、提醒按时吃药。')
  }
  try {
    const { data } = await todaySchedule(currentElder.value.user_id)
    today.value = data
  } catch (e) {
    /* 后端未启动时静默 */
  }
})
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><FirstAidKit /></el-icon>
        银龄药盾
      </div>
      <div class="tools">
        <el-button size="large" round @click="router.push('/?auto=1')">
          <el-icon><Headset /></el-icon>
          播报功能
        </el-button>
      </div>
    </header>

    <div class="page-wrap">
      <!-- 今日概览 -->
      <div class="elder-card" v-if="today && today.total > 0" style="background: linear-gradient(135deg, var(--card-bg), var(--primary-light))">
        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px">
          <div>
            <div class="elder-card-title">
              <el-icon><AlarmClock /></el-icon>
              今日用药
            </div>
            <p style="margin: 0; font-size: var(--fs-body)">
              今天共 <b style="color: var(--primary)">{{ today.total }}</b> 次，
              已完成 <b style="color: var(--safe-strong)">{{ today.taken }}</b> 次
            </p>
          </div>
          <el-button type="danger" size="large" class="el-button--elder" @click="go('schedule')">去吃药</el-button>
        </div>
      </div>

      <!-- 欢迎语 + 盾牌标识 -->
      <div class="elder-card hero-card">
        <ShieldMark :size="86" tone="brand" glyph="pill" />
        <div class="hero-text">
          <h2 class="hero-title">药认不清？字看不清？怕吃错？</h2>
          <p class="hero-sub">拍一拍，问一问，银龄药盾守护您</p>
        </div>
      </div>

      <!-- 功能入口 -->
      <el-row :gutter="16">
        <el-col :xs="12" :sm="8" v-for="m in menus" :key="m.key">
          <div class="elder-card menu-card" @click="go(m.key)" :style="{ borderTop: `6px solid ${m.color}`, cursor: 'pointer' }">
            <div class="menu-icon-wrap" :style="{ color: m.color }">
              <el-icon :size="46"><component :is="m.icon" /></el-icon>
            </div>
            <div class="menu-title">{{ m.title }}</div>
            <div class="menu-desc">{{ m.desc }}</div>
          </div>
        </el-col>
      </el-row>

      <div class="faint" style="text-align: center; font-size: var(--fs-small); margin-top: 10px">
        银龄药盾仅供用药提醒参考，不构成医疗建议，具体用药请遵医嘱
      </div>

      <!-- 底部入口：老人档案 + 算法仪表盘 -->
      <div class="entry-row">
        <div class="entry-card entry-elder" @click="router.push('/elders')">
          <el-icon><UserFilled /></el-icon>
          <div>
            <div class="entry-title">老人档案</div>
            <div class="entry-sub">当前：{{ currentElder.name }}</div>
          </div>
        </div>
        <div class="entry-card entry-dash" @click="router.push('/dashboard')">
          <el-icon><DataAnalysis /></el-icon>
          <div>
            <div class="entry-title">算法仪表盘</div>
            <div class="entry-sub">查看引擎实测数据</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.menu-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 6px 18px var(--shadow);
  transition: all 0.2s;
}
.menu-icon-wrap {
  font-size: 46px;
  text-align: center;
  min-height: 52px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.menu-title {
  font-size: var(--fs-h2);
  font-weight: 700;
  text-align: center;
  margin: 8px 0 4px;
}
.menu-desc {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  text-align: center;
}

/* ---- 首屏记忆点：盾牌 + 主色渐变 ---- */
.hero-card {
  display: flex;
  align-items: center;
  gap: 20px;
  background: linear-gradient(135deg, var(--card-bg), var(--primary-light));
  border-left: 8px solid var(--primary);
}
.hero-text { flex: 1; }
.hero-title {
  margin: 0 0 8px;
  font-size: var(--fs-h1);
  font-weight: 800;
  color: var(--primary-strong);
  line-height: 1.4;
}
.hero-sub { margin: 0; font-size: var(--fs-body); color: var(--text-secondary); }

/* ---- 底部入口：老人档案 / 算法仪表盘 ---- */
.entry-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-top: 14px;
}
@media (max-width: 560px) {
  .entry-row { grid-template-columns: 1fr; }
}
.entry-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border-radius: 12px;
  border: 2px dashed;
  cursor: pointer;
  font-size: 26px;
}
.entry-title { font-size: var(--fs-body); font-weight: 700; }
.entry-sub { font-size: var(--fs-small); font-weight: 500; margin-top: 2px; }

.entry-elder {
  color: var(--safe-strong);
  background: var(--safe-light);
  border-color: var(--safe);
}
.entry-elder:hover { background: #d9f0e2; }
.entry-dash {
  color: var(--info-strong);
  background: var(--info-light);
  border-color: var(--info);
}
.entry-dash:hover { background: #dceaf6; }
</style>
