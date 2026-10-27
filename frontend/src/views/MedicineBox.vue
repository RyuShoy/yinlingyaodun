<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { searchDrugs, checkInteractions } from '@/api'
import { speak } from '@/utils/speech'
import VerdictCard from '@/components/VerdictCard.vue'
import IngredientGraph from '@/components/IngredientGraph.vue'

const router = useRouter()
const box = ref(JSON.parse(localStorage.getItem('elder_box') || '[]'))
const searchQuery = ref('')
const searchResults = ref([])
const searching = ref(false)
const showSearch = ref(false)
const checking = ref(false)
const checkResult = ref(null)

const levelText = {
  contraindicated: { text: '绝对禁忌', cls: 'sev-contraindicated', icon: 'CircleCloseFilled' },
  severe: { text: '严重风险', cls: 'sev-severe', icon: 'CircleCloseFilled' },
  warning: { text: '谨慎联用', cls: 'sev-warning', icon: 'WarningFilled' },
  info: { text: '使用提示', cls: 'sev-info', icon: 'InfoFilled' },
  safe: { text: '未发现冲突', cls: 'sev-safe', icon: 'CircleCheckFilled' },
}

function saveBox() {
  localStorage.setItem('elder_box', JSON.stringify(box.value))
}

function removeItem(id) {
  box.value = box.value.filter((b) => b.id !== id)
  saveBox()
}

async function doSearch() {
  searching.value = true
  try {
    const { data } = await searchDrugs(searchQuery.value)
    searchResults.value = data.drugs
  } finally {
    searching.value = false
  }
}

function addDrug(d) {
  if (!box.value.find((b) => b.id === d.id)) {
    box.value.push({ id: d.id, name: d.name, brand: d.brand || '', category: d.category })
    saveBox()
    ElMessage.success(`已加入：${d.name}`)
  } else {
    ElMessage.info('药箱里已有这个药')
  }
}

async function doCheck() {
  if (box.value.length < 2) {
    ElMessage.warning('请先加入至少2种药')
    return
  }
  checking.value = true
  checkResult.value = null
  try {
    const { data } = await checkInteractions(box.value.map((b) => b.id))
    checkResult.value = data
    speak(data.summary)
  } catch (e) {
    ElMessage.error('检测失败，请确认后端服务已启动')
  } finally {
    checking.value = false
  }
}

function speakConflict(c) {
  speak(c.type === 'duplicate_ingredient'
    ? `${c.drug_a}和${c.drug_b}，都含有${c.ingredient}，不能一起吃。${c.advice}`
    : `${c.drug_a}和${c.drug_b}一起吃有风险。${c.mechanism}。${c.advice}`)
}

/** 结论卡上的一句大字：取最严重的一条，说人话 */
const verdictHeadline = computed(() => {
  const r = checkResult.value
  if (!r) return ''
  if (r.safety_level === 'safe') return `这 ${r.drug_count} 种药可以一起吃`
  const worst = r.conflicts[0]
  if (!worst) return '需要注意用药方式'
  if (worst.type === 'duplicate_ingredient') {
    return `「${worst.drug_a}」和「${worst.drug_b}」成分重复`
  }
  return `「${worst.drug_a}」和「${worst.drug_b}」不能一起吃`
})

const verdictDetail = computed(() => {
  const r = checkResult.value
  if (!r) return ''
  if (r.safety_level === 'safe') return '未发现已知相互作用，请按时按量服用'
  return `共发现 ${r.conflict_count} 条风险，请查看下方详情或咨询医生药师`
})

/** 药箱里全部药名（含厂家），供关系图区分「未涉冲突」的药 */
const boxNames = computed(() =>
  box.value.map((b) => (b.brand ? `${b.name}（${b.brand}）` : b.name))
)

onMounted(() => {
  if (searchResults.value.length === 0) doSearch()
})
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><FirstAidKit /></el-icon>
        我的药箱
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
        <div class="elder-card-title">
          药箱（{{ box.length }} 种药）
          <el-button type="primary" size="large" round @click="showSearch = !showSearch">
            <el-icon><CirclePlus /></el-icon>
            添加药品
          </el-button>
        </div>

        <!-- 搜索添加 -->
        <div v-if="showSearch" style="margin-bottom: 16px">
          <el-input
            v-model="searchQuery"
            size="large"
            placeholder="输入药名，如：阿司匹林"
            @keyup.enter="doSearch"
            style="font-size: var(--fs-body)"
          >
            <template #append>
              <el-button @click="doSearch" :loading="searching">搜索</el-button>
            </template>
          </el-input>
          <div style="margin-top: 12px; max-height: 300px; overflow-y: auto">
            <div
              v-for="d in searchResults"
              :key="d.id"
              style="display: flex; justify-content: space-between; align-items: center; padding: 10px; border-bottom: 1px solid var(--border)"
            >
              <div>
                <b style="font-size: var(--fs-body)">{{ d.name }}</b>
                <span v-if="d.brand" class="muted">（{{ d.brand }}）</span>
                <div class="faint" style="font-size: var(--fs-small)">{{ d.category }}</div>
              </div>
              <el-button type="success" @click="addDrug(d)">加入</el-button>
            </div>
            <el-empty v-if="!searching && searchResults.length === 0" description="没有找到相关药品，换个名字试试" />
          </div>
        </div>

        <el-empty
          v-if="box.length === 0 && !showSearch"
          description="药箱是空的，先添加几种药，再一键检测冲突"
        />

        <div style="display: flex; flex-wrap: wrap; gap: 12px">
          <div v-for="b in box" :key="b.id" style="background: var(--safe-light); padding: 10px 16px; border-radius: 10px; display: flex; align-items: center; gap: 10px">
            <span style="font-size: var(--fs-body); font-weight: 600">{{ b.name }}</span>
            <el-button type="danger" circle size="small" @click="removeItem(b.id)">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </div>

        <el-button
          v-if="box.length >= 2"
          type="danger"
          size="large"
          class="el-button--elder"
          style="width: 100%; margin-top: 20px; font-size: var(--fs-h2)"
          :loading="checking"
          @click="doCheck"
        >
          <el-icon><Search /></el-icon>
          一键检测药物冲突
        </el-button>
      </div>

      <!-- 检测结果 -->
      <div v-if="checkResult" class="elder-card">
        <div class="elder-card-title">检测结果</div>

        <!-- 老人端主视图：大色块 + 一句大字结论 -->
        <VerdictCard
          :level="checkResult.safety_level"
          :headline="verdictHeadline"
          :detail="verdictDetail"
          :speak-text="checkResult.summary + ' ' + checkResult.plain_summary"
        />

        <p v-if="checkResult.plain_summary" class="plain-summary">{{ checkResult.plain_summary }}</p>

        <!-- AI 推理链：药品 → 成分 → 规则 -->
        <el-collapse style="margin-top: 14px">
          <el-collapse-item name="graph">
            <template #title>
              <span class="collapse-title">
                <el-icon><Connection /></el-icon>
                查看 AI 判断依据（药品 → 成分 → 规则）
              </span>
            </template>
            <IngredientGraph :conflicts="checkResult.conflicts" :all-drugs="boxNames" />
          </el-collapse-item>

          <el-collapse-item name="detail">
            <template #title>
              <span class="collapse-title">
                <el-icon><Document /></el-icon>
                逐条风险明细（{{ checkResult.conflicts.length }} 条）
              </span>
            </template>
            <div v-for="c in checkResult.conflicts" :key="c.rule_id" class="conflict-item">
              <div class="ci-head">
                <b class="ci-title">{{ c.drug_a }} + {{ c.drug_b }}</b>
                <span class="sev-tag" :class="levelText[c.severity].cls">
                  <el-icon><component :is="levelText[c.severity].icon" /></el-icon>
                  {{ levelText[c.severity].text }}
                </span>
              </div>
              <p class="ci-line"><b>原因：</b>{{ c.mechanism }}</p>
              <p class="ci-line advice"><b>建议：</b>{{ c.advice }}</p>
              <el-button size="large" round @click="speakConflict(c)">
                <el-icon><Headset /></el-icon>
                语音讲解
              </el-button>
            </div>
          </el-collapse-item>
        </el-collapse>

        <p class="faint" style="font-size: var(--fs-small); margin-top: 12px">{{ checkResult.disclaimer }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.plain-summary {
  font-size: var(--fs-body);
  line-height: 1.9;
  white-space: pre-line;
  margin: 16px 0 0;
  padding: 16px;
  background: var(--bg);
  border-radius: 12px;
}
.collapse-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: var(--fs-body);
  font-weight: 700;
}
.conflict-item {
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 16px;
  margin-top: 14px;
}
.ci-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.ci-title { font-size: var(--fs-h2); }
.ci-line { font-size: var(--fs-body); margin: 10px 0 4px; line-height: 1.7; }
.ci-line.advice { color: var(--safe-strong); }
:deep(.el-collapse-item__header) { font-size: var(--fs-body); height: auto; padding: 12px 0; }
:deep(.el-collapse-item__content) { padding-bottom: 8px; }
</style>
