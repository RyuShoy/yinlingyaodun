<script setup>
import { speak } from '@/utils/speech'
defineProps({result:Object})
</script>
<template>
      <div v-if="result" class="elder-card">
        <div class="elder-card-title">
          解读结果
          <span v-if="result.success" class="sev-tag sev-info">
            {{ result.parsed.source === 'llm+regex' ? '在线解析' : '本机解析' }}
          </span>
        </div>

        <el-alert v-if="!result.success" :title="result.message" type="warning" :closable="false" />

        <template v-if="result.success">
          <p class="notice caution">以下为图片文字提取结果，可能存在识别错误，请对照原件核对数字、单位和适用条件。请勿据此调整药量。</p>
          <div style="background: var(--info-light); border-radius: 12px; padding: 18px; font-size: var(--fs-body); line-height: 1.8; display:flex;flex-wrap:wrap;align-items:center;gap:10px">
            <el-icon style="font-size: 24px; color: var(--info); flex-shrink: 0"><Headset /></el-icon>
            <div style="flex:1;min-width:175px">{{ result.parsed.elderly_summary }}</div>
            <el-button type="primary" size="large" round @click="speak(result.parsed.elderly_summary)">朗读摘要</el-button>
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
                <div class="pc-label">用法用量摘录</div>
                <div class="pc-value big">{{ result.parsed.usage }}</div>
              </div>
              <el-button class="pc-speak" circle size="large" aria-label="朗读用法用量摘录" @click="speak('用法用量：' + result.parsed.usage)">
                <el-icon><Headset /></el-icon>
              </el-button>
            </div>

            <div v-if="result.parsed.timing" class="pc">
              <div class="pc-icon"><el-icon><AlarmClock /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">服用时机摘录</div>
                <div class="pc-value">{{ result.parsed.timing }}</div>
              </div>
            </div>

            <div v-if="result.parsed.contraindications && result.parsed.contraindications.length" class="pc pc-danger">
              <div class="pc-icon"><el-icon><WarningFilled /></el-icon></div>
              <div class="pc-body">
                <div class="pc-label">禁忌条目</div>
                <ul class="pc-list">
                  <li v-for="(c, i) in result.parsed.contraindications" :key="i">{{ c }}</li>
                </ul>
              </div>
              <el-button class="pc-speak" circle size="large" aria-label="朗读禁忌条目"
                @click="speak('禁忌栏提取内容：' + result.parsed.contraindications.join('；'))">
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
</template>

<style scoped>
/* ---- 卡片化要点：一卡一要点，图标 + 大字，可单独朗读 ---- */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr));
  gap: 14px;
  margin-top: 16px;
}
.pc {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 18px;
  border-radius: 14px;
  border-left: 4px solid var(--border-strong);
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
