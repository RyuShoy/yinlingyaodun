<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getCurrentElder } from '@/utils/elder'
import { searchDrugs, changeBox, getBox, notifyError } from '@/api'
import { speak } from '@/utils/speech'
import VerdictCard from '@/components/VerdictCard.vue'
import IngredientGraph from '@/components/IngredientGraph.vue'

const router = useRouter()
const elder=getCurrentElder()
const snapshot=ref(null), busy=ref(false), error=ref('')
const box=computed(()=>snapshot.value?.drugs || [])
const checkResult=computed(()=>snapshot.value?.check)
const searchResults=ref([]), searchQuery=ref(''), searching=ref(false), showSearch=ref(false)
const item=ref(null)
const levelText = {
  contraindicated: { text: '高风险', cls: 'sev-contraindicated', icon: 'CircleCloseFilled' },
  severe: { text: '严重风险', cls: 'sev-severe', icon: 'CircleCloseFilled' },
  warning: { text: '谨慎联用', cls: 'sev-warning', icon: 'WarningFilled' },
  info: { text: '使用提示', cls: 'sev-info', icon: 'InfoFilled' },
  safe: { text: '未发现冲突', cls: 'sev-safe', icon: 'CircleCheckFilled' },
}

async function sync(did, action, fields){
  if(busy.value) return
  busy.value=true
  try{
    const res=action ? await changeBox(elder.user_id,did,action,fields) : await getBox(elder.user_id)
    snapshot.value=res.data
    item.value=null
    error.value=''
    if(action==='add'||!action && did===true) speak(res.data.check.summary)
    return true
  } catch(e){error.value=notifyError(e);ElMessage.error(error.value)}
  finally{busy.value=false}
}
function saveInventory(){
  sync(item.value.id,'inventory',{stock:item.value.stock??null,expiry:item.value.expiry||''})
}
async function doSearch() {
  searching.value = true
  try {
    const { data } = await searchDrugs(searchQuery.value)
    searchResults.value = data.drugs
  } catch(e){ ElMessage.error(notifyError(e)) } finally {
    searching.value = false
  }
}

const boxNames = computed(()=>box.value.map(b=>b.name+(b.brand?'（'+b.brand+'）':'')))
onMounted(()=>{sync();doSearch()})
</script>

<template>
  <div>


    <div class="page-wrap">
      <div class="elder-card">
        <div class="elder-card-title">
          {{elder.name}} · 共 {{ box.length }} 种药
          <el-button type="primary" size="large" round @click="showSearch = !showSearch">
            <el-icon><CirclePlus /></el-icon>
            添加药品
          </el-button>
        </div>

        <p class="muted">包含每日计划用药与手动添加的药品。添加或移除后自动复查。</p>
        <p v-if="error" role="alert">{{error}} <el-button @click="sync()">重试</el-button></p>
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
              <el-button type="success" @click="sync(d.id,'add')">加入</el-button>
            </div>
            <el-empty v-if="!searching && searchResults.length === 0" description="没有找到相关药品，换个名字试试" />
          </div>
        </div>

        <el-empty
          v-if="box.length === 0 && !showSearch"
          description="药箱是空的，添加药品后会自动核对"
        />

        <div class="actions between boxrow" v-for="b in box" :key="b.id">
          <div><b>{{b.name}}</b> {{b.brand}} <span class="sev-tag sev-info" v-if="b.active">有计划</span>
            <div class="muted fs-small">库存 {{b.stock??'未填'}} · 有效期至 {{b.expiry||'未填'}}</div>
          </div>
          <div class="actions">
            <el-button size="large" @click="item={...b}">登记库存</el-button>
            <el-button size="large" type="danger" plain v-if="!b.active" @click="sync(b.id,'remove')">移除</el-button>
          </div>
        </div>
        <p class="notice caution" v-for="msg in snapshot?.notices" :key="msg">{{msg}}</p>
        <div class="actions">
          <el-button type="primary" size="large" @click="sync(true)" :loading="busy">重新检测并播报</el-button>
          <el-button size="large" @click="router.push('/elders')">核对个人档案</el-button>
        </div>
        <el-dialog v-if="item" :model-value="true" width="500px" :title="item.name" @close="item=null">
          <p>手动登记剩余量，按药盒计量单位填写。余量 ≤ 3 或距有效期 ≤ 30 天时提示。</p>
          <el-input-number v-model="item.stock" :min="0" :max="100000" :precision="0" size="large"/>
          <p>有效期截止日期</p>
          <input type="date" aria-label="有效期" v-model="item.expiry" style="font:inherit"/>
          <template #footer><el-button size="large" type="primary" @click="saveInventory">保存库存</el-button></template>
        </el-dialog>
      </div>
      <div v-if="checkResult && box.length && !error && !busy" class="elder-card">
        <div class="elder-card-title">检测结果 · {{checkResult.conflict_count}} 条提示</div>
        <VerdictCard :level="checkResult.safety_level" :headline="checkResult.summary"
          detail="仅核对已收录的规则和个人档案关键词，无法排除其他风险。"
          :speak-text="checkResult.summary + ' ' + checkResult.plain_summary"/>
        <p class="plain-summary">{{checkResult.plain_summary}}</p>
        <section v-for="(c,i) in checkResult.personal" :key="i" class="notice caution">
          <b>{{c.drug_a}} · {{c.severity_label}}</b>
          <div>{{c.mechanism}}</div>
          <small>{{c.source}} · 待专业核对</small>
        </section>
        <!-- AI 推理链：药品 → 成分 → 规则 -->
        <el-collapse v-if="!checkResult.unknown_ids.length && checkResult.drug_count>=2" style="margin-top: 14px">
          <el-collapse-item name="graph">
            <template #title>
              <span class="collapse-title">
                <el-icon><Connection /></el-icon>
                查看药品、成分和匹配规则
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
            <div v-for="(c,i) in checkResult.conflicts" :key="i" class="conflict-item">
              <div class="ci-head">
                <b class="ci-title">{{ c.drug_a }} + {{ c.drug_b }}</b>
                <span class="sev-tag" :class="levelText[c.severity].cls">
                  <el-icon><component :is="levelText[c.severity].icon" /></el-icon>
                  {{ levelText[c.severity].text }}
                </span>
              </div>
              <p class="ci-line"><b>原因：</b>{{ c.mechanism }}</p>
              <small>{{c.source}}</small><p class="ci-line advice"><b>建议：</b>{{ c.advice }}</p>
              <el-button size="large" round @click="speak(c.mechanism+ c.advice)">
                <el-icon><Headset /></el-icon>
                语音讲解
              </el-button>
            </div>
          </el-collapse-item>
        </el-collapse>

        <p class="faint" style="font-size: var(--fs-small); margin-top: 12px">本地知识库待药师审核。仅供核对，请勿自行调整用药。</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.boxrow{border-top:1px solid var(--border);padding:8px 0}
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
