<script setup>
/**
 * 老人档案 —— 多老人支持
 *
 * 定位：为每位老人建档，自动分配唯一「家属绑定码」。
 *      每位老人的用药计划、打卡记录完全独立，互不干扰。
 */
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listElders, createElder } from '@/api'
import { getCurrentElder, setCurrentElder } from '@/utils/elder'
import { speak } from '@/utils/speech'
import ShieldMark from '@/components/ShieldMark.vue'

const router = useRouter()
const elders = ref([])
const loading = ref(true)
const error = ref(false)
const current = ref(getCurrentElder())

const showCreate = ref(false)
const newName = ref('')
const creating = ref(false)
const createdElder = ref(null)

async function load() {
  loading.value = true
  error.value = false
  try {
    const { data } = await listElders()
    elders.value = data.elders || []
  } catch (e) {
    error.value = true
  } finally {
    loading.value = false
  }
}

function useElder(e) {
  setCurrentElder(e)
  current.value = getCurrentElder()
  ElMessage.success(`已切换到「${e.name}」`)
  speak(`已切换到${e.name}`)
}

function openCreate() {
  showCreate.value = true
  newName.value = ''
  createdElder.value = null
}

async function doCreate() {
  const name = newName.value.trim()
  if (!name) {
    ElMessage.warning('请输入老人姓名')
    return
  }
  creating.value = true
  try {
    const { data } = await createElder(name)
    createdElder.value = data.elder
    ElMessage.success('档案已创建')
    // 逐位念出绑定码，方便老人记
    speak(`${name}的档案已创建，绑定码是 ${data.elder.family_code.split('').join(' ')}`)
    load()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '创建失败，请确认后端服务已启动')
  } finally {
    creating.value = false
  }
}

function confirmCreated() {
  if (createdElder.value) useElder(createdElder.value)
  showCreate.value = false
}

onMounted(load)
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><UserFilled /></el-icon>
        老人档案
      </div>
      <div class="tools">
        <el-button size="large" round @click="router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
      </div>
    </header>

    <div class="page-wrap" v-loading="loading">
      <div v-if="error" class="elder-card">
        <el-empty description="读不到档案列表，请确认后端服务已启动">
          <el-button type="primary" size="large" round @click="load">重新加载</el-button>
        </el-empty>
      </div>

      <template v-else>
        <!-- 说明 -->
        <div class="elder-card hero">
          <ShieldMark :size="56" tone="brand" glyph="pill" />
          <div class="hero-text">
            <div class="hero-title">为每位老人建一份档案</div>
            <div class="hero-sub">
              建好后把「绑定码」告诉子女，他们就能在「家属守护」里查看这位老人的服药情况。<b>每位老人的用药计划互相独立。</b>
            </div>
          </div>
          <el-button type="primary" size="large" round class="hero-btn" @click="openCreate">
            <el-icon><CirclePlus /></el-icon>
            新建档案
          </el-button>
        </div>

        <!-- 档案列表 -->
        <div class="elder-card">
          <div class="elder-card-title">全部档案（{{ elders.length }} 位）</div>

          <el-empty v-if="elders.length === 0" description="还没有老人档案，点上面「新建档案」建一个" />

          <div
            v-for="e in elders"
            :key="e.user_id"
            class="er-row"
            :class="{ active: e.user_id === current.user_id }"
          >
            <div class="er-main">
              <div class="er-name">
                {{ e.name }}
                <span v-if="e.user_id === current.user_id" class="er-badge">当前老人</span>
              </div>
              <div class="er-meta">
                绑定码 <b class="er-code">{{ e.family_code }}</b>
                <span class="er-dot">·</span>
                在用用药 <b>{{ e.plan_count }}</b> 条
              </div>
            </div>
            <el-button
              v-if="e.user_id !== current.user_id"
              type="primary"
              plain
              size="large"
              round
              @click="useElder(e)"
            >切换到这个老人</el-button>
            <el-icon v-else class="er-check"><CircleCheckFilled /></el-icon>
          </div>
        </div>

        <p class="tip">
          提示：切换老人后，「今日用药」和「拍照认药 → 加入用药提醒」都会记到当前老人名下。
        </p>
      </template>

      <!-- 新建档案弹窗 -->
      <el-dialog v-model="showCreate" title="新建老人档案" width="540px">
        <template v-if="!createdElder">
          <div class="ad-label">老人姓名</div>
          <el-input
            v-model="newName"
            size="large"
            maxlength="20"
            placeholder="例如：李奶奶"
            @keyup.enter="doCreate"
          />
          <p class="ad-hint">创建后系统会自动分配一个唯一的 6 位家属绑定码。</p>
        </template>

        <div v-else class="created-box">
          <el-icon class="ok-icon"><CircleCheckFilled /></el-icon>
          <div class="created-name">{{ createdElder.name }}</div>
          <div class="created-label">家属绑定码</div>
          <div class="created-code">{{ createdElder.family_code }}</div>
          <div class="created-hint">
            把这个 6 位码告诉子女，他们在「家属守护」里输入就能看到这位老人的服药情况。
          </div>
        </div>

        <template #footer>
          <template v-if="!createdElder">
            <el-button size="large" round @click="showCreate = false">取消</el-button>
            <el-button type="primary" size="large" round :loading="creating" @click="doCreate">创建</el-button>
          </template>
          <template v-else>
            <el-button size="large" round @click="showCreate = false">知道了</el-button>
            <el-button type="primary" size="large" round @click="confirmCreated">切换到这个老人</el-button>
          </template>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<style scoped>
.hero {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
}
.hero-text { flex: 1; min-width: 220px; }
.hero-title { font-size: var(--fs-h2); font-weight: 800; color: var(--text-heading); }
.hero-sub {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  line-height: 1.8;
  margin-top: 6px;
}
.hero-btn { flex-shrink: 0; }

/* ---- 档案行 ---- */
.er-row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 14px;
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}
.er-row:last-child { border-bottom: none; }
.er-row.active {
  background: var(--safe-light);
  border-left: 8px solid var(--safe);
  border-radius: 10px;
}
.er-main { flex: 1; min-width: 200px; }
.er-name {
  font-size: var(--fs-h2);
  font-weight: 800;
  color: var(--text-heading);
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.er-badge {
  font-size: var(--fs-small);
  font-weight: 700;
  color: #fff;
  background: var(--safe);
  padding: 2px 12px;
  border-radius: 999px;
}
.er-meta {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  margin-top: 6px;
}
.er-code {
  font-size: var(--fs-body);
  color: var(--primary-strong);
  letter-spacing: 2px;
}
.er-dot { margin: 0 6px; }
.er-check { font-size: 34px; color: var(--safe); flex-shrink: 0; }

.tip {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  text-align: center;
  line-height: 1.8;
  margin-top: 10px;
}

/* ---- 弹窗 ---- */
.ad-label {
  font-size: var(--fs-body);
  font-weight: 700;
  margin-bottom: 10px;
}
.ad-hint {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  margin: 12px 0 0;
  line-height: 1.8;
}
.created-box { text-align: center; padding: 8px 0 4px; }
.ok-icon { font-size: 56px; color: var(--safe); }
.created-name {
  font-size: var(--fs-h2);
  font-weight: 800;
  color: var(--text-heading);
  margin-top: 10px;
}
.created-label {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  margin-top: 18px;
}
.created-code {
  font-size: 52px;
  font-weight: 800;
  color: var(--primary-strong);
  letter-spacing: 10px;
  margin: 6px 0 4px;
  line-height: 1.2;
}
.created-hint {
  font-size: var(--fs-small);
  color: var(--text-secondary);
  line-height: 1.8;
  margin-top: 10px;
  padding: 12px;
  background: var(--info-light);
  border-left: 4px solid var(--info);
  border-radius: 10px;
  text-align: left;
}
</style>
