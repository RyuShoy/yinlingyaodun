<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api, { listElders, createElder, getBox, notifyError } from '@/api'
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

async function useElder(e) {
  code.value=''
  try{ await setCurrentElder(e) }catch(err){ ElMessage.error(notifyError(err)); return false }
  current.value = getCurrentElder()
  ElMessage.success(`已切换到「${e.name}」`)
  speak(`已切换到${e.name}`)
  return true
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
    speak(name+'的档案已创建')
    load()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '创建失败，请确认后端服务已启动')
  } finally {
    creating.value = false
  }
}

async function confirmCreated() {
  if (createdElder.value && !(await useElder(createdElder.value))) return
  showCreate.value = false
}

const code=ref(''), draft=ref(null)
const path=()=>'/elders/'+current.value.user_id
async function manage(action) {
  const root=path()
  try{
    if(action==='profile'){
      const {data}=await getBox(current.value.user_id)
      if(path()===root) draft.value={allergies:data.profile.allergies.join('、'),conditions:data.profile.conditions.join('、'),foods:data.profile.foods}
      return
    }
    if(action==='save'){
      const terms=s=>s.split(/[、,，；;]+/).map(v=>v.trim()).filter(Boolean)
      const {data}=await api.put(root+'/profile',{allergies:terms(draft.value.allergies),conditions:terms(draft.value.conditions),foods:draft.value.foods})
      draft.value=null
      ElMessage.success('档案已更新')
      if(data.drugs.length) router.push('/box')
      return
    }
    if(action==='invite'){
      await ElMessageBox.confirm('允许家属查看'+current.value.name+'今天的药名、打卡状态和近七天记录，发送核对提醒和时间建议？新授权将终止原有授权。','确认家属权限',{confirmButtonText:'同意授权',cancelButtonText:'取消'})
      const {data}=await api.post(root+'/invite')
      if(path()===root) code.value=data.code
    }else{
      if(action==='samples') await ElMessageBox.confirm('清除当前老人的全部包装特征与条码？','确认清除')
      await api.delete(root+(action==='samples'?'/samples':'/invite'))
      if(action==='revoke') code.value=''
      ElMessage.success(action==='samples'?'已清除包装参考':'家属授权已撤销')
    }
  }catch(e){if(e!=='cancel'&&e!=='close')ElMessage.error(notifyError(e))}
}
onMounted(load)
</script>

<template>
  <div>


    <div class="page-wrap" v-loading="loading">
      <div v-if="error" class="elder-card">
        <el-empty description="读不到档案列表，请确认后端服务已启动">
          <el-button type="primary" size="large" round @click="load">重新加载</el-button>
        </el-empty>
      </div>

      <template v-else>
        <!-- 说明 -->
        <div class="elder-card hero">
          <ShieldMark :size="56" />
          <div class="hero-text">
            <div class="hero-title">为每位老人建一份档案</div>
            <div class="hero-sub">
              可切换本账号下的档案。<b>每位老人的用药计划互相独立。</b>
            </div>
          </div>
          <el-button type="primary" size="large" round class="hero-btn" @click="openCreate">
            <el-icon><CirclePlus /></el-icon>
            新建档案
          </el-button>
        </div>

        <section class="elder-card">
          <div class="elder-card-title">{{current.name}} · 个人设置</div>
          <div class="actions">
            <el-button type="primary" size="large" @click="manage('profile')">过敏、病史与饮食</el-button>
            <el-button size="large" @click="manage('samples')">清除包装参考</el-button>
          </div>
          <div class="actions">
            <el-button size="large" @click="manage('invite')">授权家属查看</el-button>
            <el-button size="large" type="danger" plain @click="manage('revoke')">撤销授权</el-button>
          </div>
          <div class="notice" v-if="code">一次性授权码 <b class="er-code">{{code}}</b>
            <p>请让家属在 10 分钟内输入。授权最多 24 小时，退出主程序后失效。</p>
          </div>
        </section>
        <el-dialog v-if="draft" :model-value="true" width="580px" @close="draft=null" :title="current.name+' · 个人档案'">
          <p>仅在本机按文字匹配药名、成分和禁忌条目。不同写法可能漏检，请与专业人员核对。</p>
          <label>过敏记录（用顿号分隔）<el-input v-model="draft.allergies" size="large" placeholder="填写过敏药名或成分"/></label>
          <p><label>病史关键词（用顿号分隔）<el-input v-model="draft.conditions" size="large" placeholder="请按诊断记录填写"/></label></p>
          <b>要一起核对的饮食项目</b>
          <el-checkbox-group v-model="draft.foods">
            <el-checkbox v-for="f in ['西柚汁','蔗糖','维生素K','乙醇（酒精）']" :key="f" :value="f">{{f}}</el-checkbox>
          </el-checkbox-group>
          <template #footer><el-button size="large" type="primary" @click="manage('save')">保存并复查</el-button></template>
        </el-dialog>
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

                在用计划 <b>{{ e.plan_count }}</b> 条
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
          <p class="ad-hint">新档案默认不与家属共享。</p>
        </template>

        <div v-else class="created-box">
          <el-icon class="ok-icon"><CircleCheckFilled /></el-icon>
          <div class="created-name">{{ createdElder.name }}</div>
          <p>切换后可填写过敏史和病史，或授权家属查看。</p>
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
