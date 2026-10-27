/**
 * 适老化对比度审计
 *
 * 依据 WCAG 2.1 对比度公式，检查 frontend/src/styles/elder.css 的设计令牌。
 * 阈值依据赛题适老化硬约束：
 *   - 正文/小字文本  ≥ 4.6:1
 *   - 大字号文本(≥18.66px粗体 或 ≥24px) 与图形元素 ≥ 3.0:1
 *
 * 用法: node tools/contrast_audit.js
 */

const fs = require('fs')
const path = require('path')

const CSS_PATH = path.join(__dirname, '..', '..', 'frontend', 'src', 'styles', 'elder.css')
const WHITE = '#ffffff'

/** 从 CSS 里解析 :root 的令牌 */
function parseTokens(css) {
  const rootBlock = css.match(/:root\s*\{([\s\S]*?)\}/)
  if (!rootBlock) throw new Error('未找到 :root 块')
  const tokens = {}
  const re = /(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,8})\s*;/g
  let m
  while ((m = re.exec(rootBlock[1])) !== null) tokens[m[1]] = m[2]
  return tokens
}

function toRgb(hex) {
  let h = hex.replace('#', '')
  if (h.length === 3) h = h.split('').map((c) => c + c).join('')
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
}

function luminance(hex) {
  const [r, g, b] = toRgb(hex).map((c) =>
    c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
  )
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a, b) {
  const [l1, l2] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (l1 + 0.05) / (l2 + 0.05)
}

/** 前景令牌：按"当作正文文本使用"来要求 4.6 */
const TEXT_TOKENS = [
  '--text', '--text-heading', '--text-secondary', '--text-faint',
  '--primary', '--primary-strong',
  '--danger', '--danger-strong', '--danger-border',
  '--safe', '--safe-strong',
  '--warn', '--info', '--teal',
]

/** 用作背景色时，检查白色文字压在上面的对比度 */
const BG_TOKENS = [
  '--primary', '--primary-strong',
  '--danger', '--danger-strong', '--danger-border',
  '--safe', '--safe-strong', '--warn', '--info', '--teal',
]

function main() {
  const css = fs.readFileSync(CSS_PATH, 'utf8')
  const tokens = parseTokens(css)

  console.log('='.repeat(72))
  console.log('  设计令牌对比度审计（相对白底 #ffffff，阈值 4.6:1）')
  console.log('='.repeat(72))

  let fails = 0
  console.log('\n[A] 作为文字/前景色使用')
  console.log('  ' + '令牌'.padEnd(20) + '颜色'.padEnd(12) + '对比度'.padEnd(10) + '判定')
  for (const name of TEXT_TOKENS) {
    const hex = tokens[name]
    if (!hex) {
      console.log(`  ${name.padEnd(20)}${'(缺失)'.padEnd(12)}`)
      continue
    }
    const c = contrast(hex, WHITE)
    const pass = c >= 4.6
    if (!pass) fails++
    console.log(
      `  ${name.padEnd(20)}${hex.padEnd(12)}${c.toFixed(2).padEnd(10)}${pass ? 'OK' : '★ 不达标'}`
    )
  }

  console.log('\n[B] 作为背景色时，白字压在上面的对比度')
  console.log('  ' + '令牌'.padEnd(20) + '颜色'.padEnd(12) + '白字对比度'.padEnd(12) + '判定')
  for (const name of BG_TOKENS) {
    const hex = tokens[name]
    if (!hex) continue
    const c = contrast(hex, WHITE)
    const pass = c >= 4.6
    if (!pass && !TEXT_TOKENS.includes(name)) fails++
    console.log(
      `  ${name.padEnd(20)}${hex.padEnd(12)}${c.toFixed(2).padEnd(12)}${pass ? 'OK' : '★ 不达标'}`
    )
  }

  console.log('\n' + '='.repeat(72))
  console.log(`  文本级不达标项: ${fails}`)
  console.log('='.repeat(72))
  return fails
}

if (require.main === module) process.exit(main() > 0 ? 1 : 0)

module.exports = { contrast, parseTokens, luminance }
