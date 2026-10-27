<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { todaySchedule, checkin, deletePlan, searchDrugs, createPlan } from '@/api'
import { speak } from '@/utils/speech'
import { getCurrentElder } from '@/utils/elder'

const router = useRouter()
const schedule = ref(null)
const loading = ref(true)
const loadError = ref(false)
/** 当前老人（多老人支持）：所有计划/打卡/删除都记在这位老人名下 */
const elder = ref(getCurrentElder())

// ---- 手动加药（不依赖拍照识别，作为演示保底）----
const showAdd = ref(false)
const addQuery = ref('')
const addResults = ref([])
const addSearching = ref(false)
const selectedDrug = ref(null)
const selectedTimes = ref(['08:00'])
const saving = ref(false)
const TIME_OPTIONS = ['08:00', '12:00', '18:00', '20:00']

const stateInfo = {
  taken: { text: '已服用', cls: 'tl-taken', icon: 'CircleCheckFilled' },
  due: { text: '该吃了', cls: 'tl-due', icon: 'BellFilled' },
  upcoming: { text: '待服用', cls: 'tl-upcoming', icon: 'Clock' },
}

async function refresh() {
  elder.value = getCurrentElder()   // 从「老人档案」页切换回来后立即生效
  loading.value = true
  loadError.value = false
  try {
    const { data } = await todaySchedule(elder.value.user_id)
    schedule.value = data
  } catch (e) {
    loadError.value = true
  } finally {
    loading.value = false
  }
}

async function doCheckin(item) {
  try {
    const { data } = await checkin(item.plan_id, item.time_point, elder.value.user_id)
    if (data.success) {
      ElMessage.success('打卡成功，记得把药放回原处')
      speak(`${item.drug_name}，打卡成功`)
      refresh()
    } else {
      ElMessage.info(data.message)
    }
  } catch (e) {
    ElMessage.error('打卡失败')
  }
}

/**
 * 删除一条用药计划。
 * 注意：后端是「按计划」软删除（active=0），而一个计划可能含多个服药时段，
 * 所以删任一时段会连同该药的其他时段一起删掉——提示里要说清楚。
 */
async function doDelete(item) {
  const samePlan = schedule.value
    ? schedule.value.timeline.filter((t) => t.plan_id === item.plan_id)
    : []
  const extra = samePlan.length > 1
    ? `（这种药共 ${samePlan.length} 个时段，会一起删除）`
    : ''

  try {
    await ElMessageBox.confirm(
      `确定要删除「${item.drug_name}」${item.time_point} 这条用药安排吗？${extra}`,
      '删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger',
      }
    )
  } catch (e) {
    return // 用户点了取消
  }

  try {
    await deletePlan(item.plan_id, elder.value.user_id)
    ElMessage.success('已删除')
    speak(`已删除${item.drug_name}的用药安排`)
    refresh()
  } catch (e) {
    ElMessage.error('删除失败，请确认后端服务已启动')
  }
}

// ---- 手动加药：搜索药品 → 选时段 → 加入 ----

function openAdd() {
  showAdd.value = true
  selectedDrug.value = null
  selectedTimes.value = ['08:00']
  if (addResults.value.length === 0) doAddSearch()
}

async function doAddSearch() {
  addSearching.value = true
  try {
    const { data } = await searchDrugs(addQuery.value)
    addResults.value = data.drugs || []
  } catch (e) {
    ElMessage.error('搜索失败，请确认后端服务已启动')
  } finally {
    addSearching.value = false
  }
}

function pickDrug(d) {
  selectedDrug.value = d
  // 按说明书自动预选时段，与「拍照识药」页的规则保持一致
  const text = `${d.timing || ''}${d.usage || ''}`
  selectedTimes.value = text.includes('2次') ? ['08:00', '20:00'] : ['08:00']
}

function toggleTime(t) {
  const i = selectedTimes.value.indexOf(t)
  if (i >= 0) selectedTimes.value.splice(i, 1)
  else selectedTimes.value.push(t)
}

async function confirmAdd() {
  if (!selectedDrug.value) {
    ElMessage.warning('请先选一种药')
    return
  }
  if (selectedTimes.value.length === 0) {
    ElMessage.warning('请至少选一个服药时间')
    return
  }
  saving.value = true
  try {
    const d = selectedDrug.value
    await createPlan({
      elder_id: elder.value.user_id,
      drug_id: d.id,
      drug_name: d.name + (d.brand ? `（${d.brand}）` : ''),
      dose: d.usage || '',
      time_points: [...selectedTimes.value].sort(),
      note: d.elderly_notes || '',
    })
    ElMessage.success('已加入今日用药')
    speak(`已加入${d.name}的用药提醒`)
    showAdd.value = false
    refresh()
  } catch (e) {
    ElMessage.error('加入失败')
  } finally {
    saving.value = false
  }
}

function announce() {
  if (!schedule.value) return
  const due = schedule.value.timeline.filter((t) => t.state === 'due')
  const text = due.length > 0
    ? `您现在有${due.length}次药该吃了：${due.map((d) => d.drug_name).join('、')}。请按时服用。`
    : `今天共${schedule.value.total}次药，已完成${schedule.value.taken}次。`
  speak(text)
}

/** 环形颜色：全完成走安全绿，未完成走警示红（均为令牌，保证对比度达标） */
const ringColor = computed(() =>
  schedule.value && schedule.value.adherence === 100
    ? getComputedStyle(document.documentElement).getPropertyValue('--safe').trim() || '#1e8449'
    : getComputedStyle(document.documentElement).getPropertyValue('--danger').trim() || '#c0392b'
)

/** 一句话大字结论，替掉原来的百分比小字 */
const adherenceText = computed(() => {
  const s = schedule.value
  if (!s || s.total === 0) return '今天还没有用药安排'
  if (s.adherence === 100) return '今天的药都吃完啦'
  const due = s.timeline.filter((t) => t.state === 'due')
  if (due.length > 0) return `还有 ${due.length} 次药该吃了`
  return `还要吃 ${s.total - s.taken} 次药`
})

onMounted(refresh)
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><AlarmClock /></el-icon>
        今日用药
      </div>
      <div class="tools">
        <el-button size="large" round @click="router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
      </div>
    </header>

    <div class="page-wrap" v-loading="loading">
      <!-- 当前老人：多老人支持，点右侧可切换/新建 -->
      <div class="who-bar" @click="router.push('/elders')">
        <el-icon class="who-icon"><UserFilled /></el-icon>
        <div class="who-text">
          <span class="who-label">当前老人</span>
          <span class="who-name">{{ elder.name }}</span>
        </div>
        <span class="who-action">
          切换 / 新建档案
          <el-icon><ArrowRight /></el-icon>
        </span>
      </div>

      <!-- 后端不可用 -->
      <div class="elder-card" v-if="loadError">
        <el-empty description="暂时连不上服务，请稍后重试">
          <el-button type="primary" size="large" round @click="refresh">
            <el-icon><RefreshRight /></el-icon>
            重新加载
          </el-button>
        </el-empty>
      </div>

      <!-- 概览：老人端主视图，环形进度做大做粗，靠形状与颜色识别 -->
      <div class="elder-card" v-if="schedule" style="text-align: center">
        <div class="elder-card-title" style="justify-content: center">
          <el-icon><Calendar /></el-icon>
          {{ schedule.date }}
        </div>

        <div class="ring-wrap">
          <el-progress
            type="circle"
            :percentage="schedule.adherence"
            :width="210"
            :stroke-width="22"
            :color="ringColor"
          >
            <div class="ring-inner">
              <div class="ring-frac">{{ schedule.taken }}<span class="ring-sep">/</span>{{ schedule.total }}</div>
              <div class="ring-label">已服用</div>
            </div>
          </el-progress>
        </div>

        <!-- 一句话大字结论 -->
        <div class="ring-verdict" :class="schedule.adherence === 100 ? 'ok' : 'todo'">
          <el-icon><component :is="schedule.adherence === 100 ? 'CircleCheckFilled' : 'AlarmClock'" /></el-icon>
          {{ adherenceText }}
        </div>

        <el-button type="primary" size="large" round style="margin-top: 14px" @click="announce">
          <el-icon><Headset /></el-icon>
          播报今日安排
        </el-button>
      </div>

      <!-- 时间轴 -->
      <div class="elder-card" v-if="schedule">
        <div class="elder-card-title">
          用药时间轴
          <el-button type="primary" size="large" round @click="openAdd">
            <el-icon><CirclePlus /></el-icon>
            手动加药
          </el-button>
        </div>
        <el-empty v-if="schedule.total === 0" description="今天还没有用药安排">
          <div class="empty-actions">
            <el-button type="danger" size="large" round @click="router.push('/recognize')">
              <el-icon><Camera /></el-icon>
              去拍照认药
            </el-button>
            <el-button type="primary" size="large" round @click="openAdd">
              <el-icon><CirclePlus /></el-icon>
              手动加药
            </el-button>
          </div>
        </el-empty>

        <div v-for="(item, idx) in schedule.timeline" :key="idx"
          style="display: flex; align-items: center; gap: 14px; padding: 16px 10px; border-bottom: 2px solid #f0f0f0">
          <div style="font-size: var(--fs-num); font-weight: 800; min-width: 80px; text-align: center">{{ item.time_point }}</div>
          <div style="flex: 1">
            <div style="font-size: var(--fs-body); font-weight: 700">{{ item.drug_name }}</div>
            <div class="muted" style="font-size: var(--fs-small)" v-if="item.dose">{{ item.dose }}</div>
            <div :class="stateInfo[item.state].cls" style="font-size: var(--fs-small); display: flex; align-items: center; gap: 4px">
              <el-icon><component :is="stateInfo[item.state].icon" /></el-icon>
              {{ stateInfo[item.state].text }}
            </div>
          </div>
          <el-button
            v-if="!item.taken"
            type="success"
            size="large"
            class="el-button--elder"
            style="min-width: 120px"
            @click="doCheckin(item)"
          >
            吃完了
          </el-button>
          <el-icon v-else style="font-size: 30px; color: var(--safe)"><CircleCheckFilled /></el-icon>

          <!-- 单条删除：圆形图标按钮，不抢「吃完了」的视觉重点 -->
          <el-button
            type="danger"
            plain
            circle
            size="large"
            title="删除这条用药安排"
            aria-label="删除这条用药安排"
            @click="doDelete(item)"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 手动加药弹窗：不依赖拍照识别，作为演示保底 -->
      <el-dialog v-model="showAdd" title="手动添加用药" width="620px" top="6vh">
        <div class="ad-step">
          <div class="ad-label"><span class="ad-num">1</span>搜索药品</div>
          <el-input
            v-model="addQuery"
            size="large"
            placeholder="输入药名，如：阿司匹林"
            clearable
            @keyup.enter="doAddSearch"
          >
            <template #append>
              <el-button @click="doAddSearch" :loading="addSearching">搜索</el-button>
            </template>
          </el-input>
          <div v-if="addResults.length" class="ad-results">
            <div
              v-for="d in addResults"
              :key="d.id"
              class="ad-item"
              :class="{ active: selectedDrug && selectedDrug.id === d.id }"
              @click="pickDrug(d)"
            >
              <div class="ad-item-name">
                {{ d.name }}<span v-if="d.brand" class="ad-item-brand">（{{ d.brand }}）</span>
              </div>
              <div class="ad-item-cat">{{ d.category }}</div>
            </div>
          </div>
          <div v-else-if="!addSearching" class="ad-empty">没有找到药品，换个名字试试</div>
        </div>

        <div class="ad-step" v-if="selectedDrug">
          <div class="ad-label"><span class="ad-num">2</span>选择服药时间</div>
          <div class="ad-times">
            <el-button
              v-for="t in TIME_OPTIONS"
              :key="t"
              size="large"
              round
              :type="selectedTimes.includes(t) ? 'primary' : 'default'"
              @click="toggleTime(t)"
            >{{ t }}</el-button>
          </div>
          <div class="ad-preview">
            将加入：<b>{{ selectedDrug.name }}</b>
            · {{ selectedTimes.length ? selectedTimes.slice().sort().join('、') : '未选时间' }}
          </div>
        </div>

        <template #footer>
          <el-button size="large" round @click="showAdd = false">取消</el-button>
          <el-button
            type="primary"
            size="large"
            round
            :loading="saving"
            :disabled="!selectedDrug || selectedTimes.length === 0"
            @click="confirmAdd"
          >加入今日用药</el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<style scoped>
.ring-wrap { display: flex; justify-content: center; margin: 8px 0 4px; }
.ring-inner { line-height: 1.15; }
.ring-frac {
  font-size: 46px;
  font-weight: 800;
  color: var(--text-heading);
}
.ring-sep { font-size: 30px; color: var(--text-faint); margin: 0 2px; }
.ring-label { font-size: var(--fs-small); color: var(--text-secondary); margin-top: 2px; }

.ring-verdict {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  margin-top: 16px;
  padding: 12px 26px;
  border-radius: 999px;
  font-size: var(--fs-h2);
  font-weight: 800;
  border: 3px solid;
}
.ring-verdict.ok { color: var(--safe-strong); border-color: var(--safe); background: var(--safe-light); }
.ring-verdict.todo { color: var(--danger-strong); border-color: var(--danger); background: var(--danger-light); }

.tl-row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 10px;
  border-bottom: 2px solid var(--border);
}

/* ---- 手动加药弹窗 ---- */
.empty-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;
}
.ad-step { margin-bottom: 20px; }
.ad-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--fs-body);
  font-weight: 700;
  margin-bottom: 10px;
}
.ad-num {
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: var(--fs-small);
  flex-shrink: 0;
}
.ad-results {
  margin-top: 10px;
  max-height: 240px;
  overflow-y: auto;
  border: 2px solid var(--border);
  border-radius: 12px;
}
.ad-item {
  padding: 12px 14px;
  border-bottom: 1px solid var(--border);
  cursor: pointer;
}
.ad-item:last-child { border-bottom: none; }
.ad-item:hover { background: var(--bg); }
.ad-item.active {
  background: var(--primary-light);
  border-left: 6px solid var(--primary);
}
.ad-item-name { font-size: var(--fs-body); font-weight: 700; }
.ad-item-brand { color: var(--text-secondary); font-weight: 400; }
.ad-item-cat { font-size: var(--fs-small); color: var(--text-secondary); margin-top: 2px; }
.ad-empty {
  margin-top: 10px;
  padding: 16px;
  text-align: center;
  font-size: var(--fs-small);
  color: var(--text-faint);
}
.ad-times { display: flex; gap: 10px; flex-wrap: wrap; }
.ad-preview {
  margin-top: 12px;
  padding: 12px 14px;
  border-radius: 10px;
  background: var(--info-light);
  border-left: 4px solid var(--info);
  font-size: var(--fs-small);
  color: var(--info-strong);
  line-height: 1.7;
}

/* ---- 当前老人条 ---- */
.who-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  margin-bottom: 14px;
  border-radius: 12px;
  background: var(--safe-light);
  border: 2px solid var(--safe);
  cursor: pointer;
  flex-wrap: wrap;
}
.who-bar:hover { background: #d9f0e2; }
.who-icon { font-size: 26px; color: var(--safe-strong); flex-shrink: 0; }
.who-text { display: flex; align-items: baseline; gap: 10px; flex: 1; }
.who-label { font-size: var(--fs-small); color: var(--safe-strong); font-weight: 600; }
.who-name { font-size: var(--fs-h2); font-weight: 800; color: var(--safe-strong); }
.who-action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: var(--fs-small);
  font-weight: 700;
  color: var(--safe-strong);
}
</style>
