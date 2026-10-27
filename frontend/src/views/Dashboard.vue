<script setup>
/**
 * 算法仪表盘
 *
 * 定位：把「我们的 AI 强」从形容词变成数字。
 *      所有数据由后端 /api/metrics 现场读出（资产规模现场统计、
 *      延迟现场基准测试、全量评估结论读离线报告），页面不硬编码任何指标。
 *
 * 面向：评委 / 答辩演示 / 家属端技术透明化。老人端入口从首页进入，不做主推。
 */
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getMetrics } from '@/api'
import ShieldMark from '@/components/ShieldMark.vue'
import { speak } from '@/utils/speech'

const router = useRouter()
const data = ref(null)
const loading = ref(true)
const error = ref(false)

async function load() {
  loading.value = true
  error.value = false
  try {
    const res = await getMetrics()
    data.value = res.data
  } catch (e) {
    error.value = true
  } finally {
    loading.value = false
  }
}

function announce() {
  if (!data.value) return
  const a = data.value.assets
  const l = data.value.latency
  speak(
    `平台共收录${a.drugs}种老年常用药，${a.pair_rules + a.duplicate_rules}条用药规则，` +
    `${a.knowledge_docs}篇知识文档。药品匹配平均${l.drug_match_ms}毫秒，冲突检测${l.interaction_check_ms}毫秒。`
  )
}

onMounted(load)
</script>

<template>
  <div>
    <header class="top-bar">
      <div class="title">
        <el-icon style="font-size: 30px"><DataAnalysis /></el-icon>
        算法仪表盘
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
        <el-empty description="读不到指标数据，请确认后端服务已启动">
          <el-button type="primary" size="large" round @click="load">重新加载</el-button>
        </el-empty>
      </div>

      <template v-if="data">
        <!-- 页首 -->
        <div class="elder-card dash-hero">
          <ShieldMark :size="64" tone="brand" glyph="pill" />
          <div>
            <div class="dash-title">四大引擎全部本地运行</div>
            <div class="dash-sub">
              OCR 识药 · 说明书解析 · 相互作用规则引擎 · 向量检索问答
              <br />
              弱网/离线可用，老人用药数据不出设备
            </div>
          </div>
          <el-button size="large" round class="dash-speak" @click="announce">
            <el-icon><Headset /></el-icon>
            播报
          </el-button>
        </div>

        <!-- 数据资产 -->
        <div class="elder-card">
          <div class="elder-card-title">
            <el-icon><Files /></el-icon>
            数据资产
            <span class="src-hint">现场统计</span>
          </div>
          <div class="stat-grid">
            <div class="stat">
              <div class="stat-num">{{ data.assets.drugs }}</div>
              <div class="stat-label">药品库</div>
            </div>
            <div class="stat">
              <div class="stat-num">{{ data.assets.pair_rules }}</div>
              <div class="stat-label">两两相互作用规则</div>
            </div>
            <div class="stat">
              <div class="stat-num">{{ data.assets.duplicate_rules }}</div>
              <div class="stat-label">重复成分规则</div>
            </div>
            <div class="stat">
              <div class="stat-num">{{ data.assets.class_mappings }}</div>
              <div class="stat-label">类别成分映射</div>
            </div>
            <div class="stat">
              <div class="stat-num">{{ data.assets.knowledge_docs }}</div>
              <div class="stat-label">知识文档</div>
            </div>
            <div class="stat">
              <div class="stat-num">{{ data.assets.vector_segments }}</div>
              <div class="stat-label">向量知识段</div>
            </div>
          </div>
        </div>

        <!-- 实测延迟 -->
        <div class="elder-card">
          <div class="elder-card-title">
            <el-icon><Timer /></el-icon>
            实测延迟（CPU）
            <span class="src-hint">{{ data.latency.samples }} 次取中位数</span>
          </div>
          <div class="lat-grid">
            <div class="lat">
              <div class="lat-num">{{ data.latency.drug_match_ms }}<span class="lat-unit">ms</span></div>
              <div class="lat-label">药品匹配（含索引扫描）</div>
              <div class="lat-bar"><i :style="{ width: Math.min(100, data.latency.drug_match_ms) + '%' }"></i></div>
            </div>
            <div class="lat">
              <div class="lat-num">{{ data.latency.interaction_check_ms }}<span class="lat-unit">ms</span></div>
              <div class="lat-label">冲突检测（两药组合）</div>
              <div class="lat-bar fast"><i :style="{ width: Math.max(2, Math.min(100, data.latency.interaction_check_ms * 20)) + '%' }"></i></div>
            </div>
          </div>
        </div>

        <!-- 全量评估 -->
        <div class="elder-card" v-if="data.offline_eval && data.offline_eval.available">
          <div class="elder-card-title">
            <el-icon><TrendCharts /></el-icon>
            全量评估结论
            <span class="src-hint">离线脚本</span>
          </div>
          <table class="metric-table">
            <tbody>
              <tr>
                <td class="k">测试组合总数</td>
                <td class="v">{{ data.offline_eval.combos }} 种（药库两两全组合）</td>
              </tr>
              <tr>
                <td class="k">对级召回率</td>
                <td class="v ok">{{ data.offline_eval.pair_recall }}</td>
              </tr>
              <tr>
                <td class="k">规则级召回率</td>
                <td class="v ok">{{ data.offline_eval.rule_recall }}</td>
              </tr>
              <tr>
                <td class="k">红黄绿分级正确率</td>
                <td class="v ok">{{ data.offline_eval.grade_accuracy }}</td>
              </tr>
              <tr>
                <td class="k">负样本误报率</td>
                <td class="v ok">{{ data.offline_eval.false_positive_rate }}</td>
              </tr>
              <tr>
                <td class="k">模糊匹配增益</td>
                <td class="v ok">{{ data.offline_eval.noise_gain }}（OCR 噪声下）</td>
              </tr>
            </tbody>
          </table>
          <p class="dash-note">
            数据来源：<b>{{ data.offline_eval.source }}</b>，由 <b>{{ data.offline_eval.script }}</b> 固定随机种子跑出，可复现。
          </p>
        </div>

        <!-- 运行模式 -->
        <div class="elder-card">
          <div class="elder-card-title">
            <el-icon><Cpu /></el-icon>
            运行模式与关键参数
          </div>
          <table class="metric-table">
            <tbody>
              <tr>
                <td class="k">问答生成</td>
                <td class="v">
                  <span class="pill" :class="data.runtime.llm_mode === 'deepseek_online' ? 'on' : 'off'">
                    {{ data.runtime.llm_label }}
                  </span>
                </td>
              </tr>
              <tr>
                <td class="k">嵌入模型</td>
                <td class="v">
                  {{ data.runtime.embedding_model }}
                  <span class="pill" :class="data.runtime.embedder_ready ? 'on' : 'off'">
                    {{ data.runtime.embedder_ready ? '本地已就位' : '缺失' }}
                  </span>
                </td>
              </tr>
              <tr>
                <td class="k">OCR 引擎</td>
                <td class="v">{{ data.runtime.ocr_engine }}</td>
              </tr>
              <tr>
                <td class="k">OCR 置信度阈值</td>
                <td class="v">{{ data.runtime.ocr_conf_threshold }}</td>
              </tr>
              <tr>
                <td class="k">匹配命中阈值</td>
                <td class="v">{{ data.runtime.match_score_threshold }} 分</td>
              </tr>
              <tr>
                <td class="k">检索 Top-K</td>
                <td class="v">{{ data.runtime.rag_top_k }}</td>
              </tr>
              <tr>
                <td class="k">数据是否出本机</td>
                <td class="v ok">{{ data.runtime.all_local ? '否，全部本地运行' : '部分依赖外部服务' }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <p class="dash-foot">{{ data.disclaimer }}</p>
      </template>
    </div>
  </div>
</template>

<style scoped>
.dash-hero {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
}
.dash-title { font-size: var(--fs-h1); font-weight: 800; color: var(--text-heading); }
.dash-sub { font-size: var(--fs-small); color: var(--text-secondary); line-height: 1.8; margin-top: 6px; }
.dash-speak { margin-left: auto; }

.src-hint {
  font-size: var(--fs-small);
  font-weight: 600;
  color: var(--info-strong);
  background: var(--info-light);
  padding: 3px 10px;
  border-radius: 999px;
  margin-left: auto;
}

/* ---- 资产统计格 ---- */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 14px;
}
.stat {
  background: var(--bg);
  border: 2px solid var(--border);
  border-radius: 12px;
  padding: 16px 12px;
  text-align: center;
}
.stat-num {
  font-size: 38px;
  font-weight: 800;
  color: var(--primary);
  line-height: 1.1;
}
.stat-label { font-size: var(--fs-small); color: var(--text-secondary); margin-top: 6px; }

/* ---- 延迟 ---- */
.lat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 620px) { .lat-grid { grid-template-columns: 1fr; } }
.lat {
  background: var(--bg);
  border-radius: 12px;
  padding: 16px;
}
.lat-num { font-size: 34px; font-weight: 800; color: var(--text-heading); }
.lat-unit { font-size: var(--fs-small); font-weight: 600; color: var(--text-secondary); margin-left: 3px; }
.lat-label { font-size: var(--fs-small); color: var(--text-secondary); margin: 6px 0 10px; }
.lat-bar { height: 12px; background: var(--border); border-radius: 6px; overflow: hidden; }
.lat-bar i { display: block; height: 100%; background: var(--warn); border-radius: 6px; }
.lat-bar.fast i { background: var(--safe); }

/* ---- 指标表 ---- */
.metric-table { width: 100%; border-collapse: collapse; font-size: var(--fs-body); }
.metric-table td { padding: 11px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
.metric-table td.k { width: 190px; font-weight: 700; color: var(--text-secondary); }
.metric-table td.v { color: var(--text); }
.metric-table td.v.ok { font-weight: 700; color: var(--safe-strong); }

.pill {
  display: inline-block;
  font-size: var(--fs-small);
  font-weight: 700;
  padding: 3px 12px;
  border-radius: 999px;
  border: 2px solid;
}
.pill.on { color: var(--safe-strong); border-color: var(--safe); background: var(--safe-light); }
.pill.off { color: var(--warn-strong); border-color: var(--warn); background: var(--warn-light); }

.dash-note, .dash-foot { font-size: var(--fs-small); color: var(--text-secondary); line-height: 1.8; margin: 12px 0 0; }
.dash-foot { text-align: center; margin-top: 4px; }
</style>
